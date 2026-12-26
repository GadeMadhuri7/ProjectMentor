import tempfile
import zipfile
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import delete, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Project, ProjectAnalysis, ProjectChunkEmbedding
from app.schemas import (
    ProjectAskRequest,
    ProjectAssistantRequest,
    ProjectCreate,
    ProjectPatch,
    ProjectResponse,
    ProjectRetrievalRequest,
    ProjectUpdate,
)
from app.services.assistant_service import (
    ProjectEvidenceUnavailableError,
    ask_project_assistant,
)
from app.services.embedding_service import (
    EmbeddingGenerationError,
    generate_embeddings,
)
from app.services.project_analyzer import analyze_project, extract_zip_safely
from app.services.retrieval_service import ProjectNotFoundError, retrieve_project_chunks
from app.services.groq_service import GroqGenerationError, public_groq_error_detail
from app.services.rag_service import ask_project


router = APIRouter(prefix='/projects', tags=['projects'])
MAX_UPLOAD_BYTES = 50 * 1024 * 1024


@router.get('', response_model=list[ProjectResponse])
def list_projects(db: Session = Depends(get_db)):
    try:
        statement = select(Project).order_by(Project.created_at.desc())
        return db.scalars(statement).all()
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail='Projects could not be retrieved.') from None


@router.post('', response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
def create_project(project_data: ProjectCreate, db: Session = Depends(get_db)):
    try:
        project = Project(**project_data.model_dump())
        db.add(project)
        db.commit()
        db.refresh(project)
        return project
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail='The project could not be created.') from None


@router.get('/{project_id}', response_model=ProjectResponse)
def get_project(project_id: int, db: Session = Depends(get_db)):
    try:
        project = db.get(Project, project_id)
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail='The project could not be retrieved.') from None
    if project is None:
        raise HTTPException(status_code=404, detail='Project not found.')
    return project


@router.put('/{project_id}', response_model=ProjectResponse)
def replace_project(project_id: int, project_data: ProjectUpdate, db: Session = Depends(get_db)):
    try:
        project = db.get(Project, project_id)
        if project is None:
            raise HTTPException(status_code=404, detail='Project not found.')
        project.name = project_data.name
        project.description = project_data.description
        db.commit()
        db.refresh(project)
        return project
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail='The project could not be updated.') from None


@router.patch('/{project_id}', response_model=ProjectResponse)
def patch_project(project_id: int, project_data: ProjectPatch, db: Session = Depends(get_db)):
    try:
        project = db.get(Project, project_id)
        if project is None:
            raise HTTPException(status_code=404, detail='Project not found.')
        for field, value in project_data.model_dump(exclude_unset=True).items():
            setattr(project, field, value)
        db.commit()
        db.refresh(project)
        return project
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail='The project could not be updated.') from None


@router.delete('/{project_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    try:
        project = db.get(Project, project_id)
        if project is None:
            raise HTTPException(status_code=404, detail='Project not found.')
        db.delete(project)
        db.commit()
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(status_code=500, detail='The project could not be deleted.') from None


@router.post('/analyze')
async def analyze_uploaded_project(
    file: UploadFile = File(...),
    project_id: int = Form(...),
    db: Session = Depends(get_db),
):
    if not file.filename or Path(file.filename).suffix.lower() != '.zip':
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Upload a ZIP archive.')

    archive_path: Path | None = None
    try:
        try:
            project = db.get(Project, project_id)
        except SQLAlchemyError:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='The project could not be loaded.',
            ) from None
        if project is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Project not found.')

        with tempfile.NamedTemporaryFile(delete=False, suffix='.zip') as temporary_archive:
            archive_path = Path(temporary_archive.name)
            total_size = 0
            while chunk := await file.read(1024 * 1024):
                total_size += len(chunk)
                if total_size > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail='Archive exceeds the 50 MB upload limit.',
                    )
                temporary_archive.write(chunk)

        if not zipfile.is_zipfile(archive_path):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='The uploaded file is not a valid ZIP archive.')

        with tempfile.TemporaryDirectory(prefix='projectmentor-analysis-') as temporary_directory:
            extracted_path = Path(temporary_directory)
            extract_zip_safely(archive_path, extracted_path)
            project_root = _find_project_root(extracted_path)
            analysis_data = analyze_project(project_root, Path(file.filename).stem)
        try:
            analysis = db.get(ProjectAnalysis, project_id)
            if analysis is None:
                analysis = ProjectAnalysis(project_id=project_id, analysis_data=analysis_data)
                db.add(analysis)
            else:
                analysis.analysis_data = analysis_data
            db.execute(
                delete(ProjectChunkEmbedding).where(
                    ProjectChunkEmbedding.project_id == project_id,
                )
            )
            db.commit()
        except SQLAlchemyError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail='Project analysis could not be saved.',
            ) from None
        return analysis_data
    except HTTPException:
        raise
    except (OSError, ValueError, zipfile.BadZipFile):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='The archive could not be safely analyzed.')
    finally:
        await file.close()
        if archive_path:
            archive_path.unlink(missing_ok=True)


@router.get('/{project_id}/analysis')
def get_project_analysis(project_id: int, db: Session = Depends(get_db)):
    try:
        analysis = db.get(ProjectAnalysis, project_id)
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='Project analysis could not be retrieved.',
        ) from None
    if analysis is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Project analysis not found.')
    return analysis.analysis_data


@router.post('/{project_id}/embeddings')
def generate_project_embeddings(project_id: int, db: Session = Depends(get_db)):
    try:
        analysis = db.get(ProjectAnalysis, project_id)
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='Project analysis could not be loaded for embedding.',
        ) from None
    if analysis is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Project analysis not found.')

    analysis_data = analysis.analysis_data
    if not isinstance(analysis_data, dict):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Project analysis does not contain valid source chunks; reanalyze the project.',
        )
    source_chunks = analysis_data.get('source_chunks')
    if not isinstance(source_chunks, list):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail='Project analysis does not contain source chunks; reanalyze the project.',
        )
    db.rollback()
    try:
        embeddings = generate_embeddings(source_chunks)
    except EmbeddingGenerationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail='Source embeddings could not be generated. Check the configured embedding provider and backend logs.',
        ) from None

    try:
        current_analysis = db.scalar(
            select(ProjectAnalysis)
            .where(ProjectAnalysis.project_id == project_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if (
            current_analysis is None
            or current_analysis.analysis_data.get('source_chunks') != source_chunks
        ):
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail='Project analysis changed while embeddings were being generated.',
            )

        db.execute(
            delete(ProjectChunkEmbedding).where(
                ProjectChunkEmbedding.project_id == project_id,
            )
        )
        db.add_all([
            ProjectChunkEmbedding(
                project_id=project_id,
                source_path=embedding['path'],
                chunk_index=embedding['chunk_index'],
                start_line=embedding['start_line'],
                end_line=embedding['end_line'],
                provider=embedding['provider'],
                model=embedding['model'],
                dimension=embedding['dimension'],
                vector=embedding['vector'],
            )
            for embedding in embeddings
        ])
        db.commit()
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='Project embeddings could not be saved.',
        ) from None

    return {
        'project_id': project_id,
        'embedding_count': len(embeddings),
        'dimensions': sorted({embedding['dimension'] for embedding in embeddings}),
    }


@router.post('/{project_id}/retrieve')
def retrieve_project_analysis(
    project_id: int,
    request: ProjectRetrievalRequest,
    db: Session = Depends(get_db),
):
    try:
        results = retrieve_project_chunks(db, project_id, request.question, request.top_k)
    except ProjectNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Project not found.') from None
    except EmbeddingGenerationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail='Question embedding could not be generated. Check the configured embedding provider and backend logs.',
        ) from None
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='Project retrieval could not be completed.',
        ) from None
    except ValueError:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Question must not be empty.') from None

    return {
        'project_id': project_id,
        'question': request.question,
        'results': results,
    }


@router.post('/{project_id}/ask')
def ask_project_question(
    project_id: int,
    request: ProjectAskRequest,
    db: Session = Depends(get_db),
):
    try:
        return ask_project(db, project_id, request.question)
    except ProjectNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Project not found.') from None
    except EmbeddingGenerationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail='Question embedding could not be generated with the configured provider.',
        ) from None
    except GroqGenerationError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=public_groq_error_detail(error),
        ) from None
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='Project question could not be processed.',
        ) from None
    except ValueError as error:
        detail = 'Question is too long.' if 'too long' in str(error) else 'Question must not be empty.'
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail) from None


@router.post('/{project_id}/assistant')
def assist_with_project(
    project_id: int,
    request: ProjectAssistantRequest,
    db: Session = Depends(get_db),
):
    try:
        return ask_project_assistant(
            db,
            project_id,
            request.question,
            [message.model_dump() for message in request.conversation],
        )
    except ProjectNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Project not found.') from None
    except ProjectEvidenceUnavailableError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from None
    except EmbeddingGenerationError:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail='Question embedding could not be generated. Check the configured embedding provider and backend logs.',
        ) from None
    except GroqGenerationError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=public_groq_error_detail(error),
        ) from None
    except SQLAlchemyError:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail='Project assistant request could not be processed.',
        ) from None
    except ValueError as error:
        message = str(error)
        if 'conversation' in message.lower():
            detail = 'Conversation is invalid or exceeds configured limits.'
        elif 'too long' in message:
            detail = 'Question is too long.'
        else:
            detail = 'Question must not be empty.'
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=detail) from None


def _find_project_root(extracted_path: Path) -> Path:
    entries = list(extracted_path.iterdir())
    directories = [entry for entry in entries if entry.is_dir()]
    files = [entry for entry in entries if entry.is_file()]
    if len(directories) == 1 and not files:
        return directories[0]
    return extracted_path