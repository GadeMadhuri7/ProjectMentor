import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Project, ProjectAnalysis, ProjectChunkEmbedding


class ProjectCrudApiTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            'sqlite:///:memory:',
            connect_args={'check_same_thread': False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.SessionLocal = sessionmaker(bind=self.engine, autocommit=False, autoflush=False)

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app, raise_server_exceptions=True)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.client.close()
        self.engine.dispose()

    def test_crud_positive_flow_and_persistence(self):
        created = self.client.post(
            '/api/projects',
            json={'name': '  Demo API  ', 'description': '  FastAPI project  '},
        )
        self.assertEqual(created.status_code, 201, created.text)
        project = created.json()
        self.assertEqual(project['name'], 'Demo API')
        self.assertEqual(project['description'], 'FastAPI project')

        listed = self.client.get('/api/projects')
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([item['id'] for item in listed.json()], [project['id']])

        fetched = self.client.get(f'/api/projects/{project["id"]}')
        self.assertEqual(fetched.status_code, 200)

        replaced = self.client.put(
            f'/api/projects/{project["id"]}',
            json={'name': 'Replaced', 'description': None},
        )
        self.assertEqual(replaced.status_code, 200)
        self.assertEqual(replaced.json()['description'], None)

        patched = self.client.patch(
            f'/api/projects/{project["id"]}',
            json={'name': 'Patched'},
        )
        self.assertEqual(patched.status_code, 200)
        self.assertEqual(patched.json()['name'], 'Patched')
        self.assertIsNone(patched.json()['description'])

        deleted = self.client.delete(f'/api/projects/{project["id"]}')
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(self.client.get(f'/api/projects/{project["id"]}').status_code, 404)

    def test_empty_name_invalid_patch_and_missing_project(self):
        empty = self.client.post('/api/projects', json={'name': '   ', 'description': ''})
        self.assertEqual(empty.status_code, 422)

        malformed = self.client.post('/api/projects', json={'description': 'missing name'})
        self.assertEqual(malformed.status_code, 422)

        missing_id = 9999
        self.assertEqual(self.client.get(f'/api/projects/{missing_id}').status_code, 404)
        self.assertEqual(
            self.client.put(
                f'/api/projects/{missing_id}',
                json={'name': 'Missing', 'description': None},
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.patch(f'/api/projects/{missing_id}', json={'name': 'Missing'}).status_code,
            404,
        )
        self.assertEqual(self.client.delete(f'/api/projects/{missing_id}').status_code, 404)
        self.assertEqual(
            self.client.patch('/api/projects/1', json={}).status_code,
            422,
        )

    def test_delete_cascades_analysis_and_embeddings(self):
        db = self.SessionLocal()
        project = Project(name='Cascade')
        db.add(project)
        db.commit()
        db.refresh(project)
        db.add(ProjectAnalysis(project_id=project.id, analysis_data={'technologies': []}))
        db.add(ProjectChunkEmbedding(
            project_id=project.id,
            source_path='main.py',
            chunk_index=0,
            start_line=1,
            end_line=1,
            provider='test',
            model='test',
            dimension=2,
            vector=[1.0, 0.0],
        ))
        db.commit()
        project_id = project.id
        db.close()

        deleted = self.client.delete(f'/api/projects/{project_id}')
        self.assertEqual(deleted.status_code, 204)

        db = self.SessionLocal()
        self.assertIsNone(db.get(Project, project_id))
        self.assertIsNone(db.get(ProjectAnalysis, project_id))
        self.assertEqual(db.query(ProjectChunkEmbedding).filter_by(project_id=project_id).count(), 0)
        db.close()
