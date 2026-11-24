"""Exercise the distributed public source, without API credentials or private data."""
import subprocess
import sys
import zipfile
from pathlib import Path


def test_archived_demo_approval_and_exports(tmp_path, monkeypatch):
    source = tmp_path / 'source'
    with zipfile.ZipFile(Path(__file__).resolve().parents[1] / 'ProductSense-reviewed-app-source.zip') as archive:
        archive.extractall(source)
    # Other tests import the checkout at collection time. Use a separate process
    # so this smoke test always exercises the actual downloaded archive.
    monkeypatch.setenv('GEMINI_FREE_TIER_CONFIRMED', 'false')
    monkeypatch.setenv('GEMINI_PUBLIC_DATA_CONFIRMED', 'false')
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    monkeypatch.setenv('PRODUCTSENSE_DATA_DIR', str(tmp_path / 'runtime'))
    subprocess.run([sys.executable, '-I', str(Path(__file__).resolve()), str(source)],
                   cwd=source, check=True, timeout=90)


def exercise_archive(source):
    sys.path.insert(0, str(source))
    from app.main import app
    from fastapi.testclient import TestClient
    with TestClient(app) as client:
        assert client.get('/api/health').json() == {'status': 'ok'}
        response = client.post('/api/sessions/demo', json={'mode': 'demo'})
        assert response.status_code == 201
        sid = response.json()['id']
        assert client.post(f'/api/sessions/{sid}/approve', json={'opportunity_id': 'missing'}).status_code == 409
        assert client.post(f'/api/sessions/{sid}/analyze').status_code == 202
        state = client.get(f'/api/sessions/{sid}').json()
        assert state['opportunities'], state
        evidence = [rid for group in state['groups'] for rid in group['evidence_ids']]
        assert sorted(evidence) == sorted(row['id'] for row in state['feedback'])
        response = client.post(f'/api/sessions/{sid}/approve', json={'opportunity_id': state['opportunities'][0]['id']})
        assert response.status_code == 202
        state = client.get(f'/api/sessions/{sid}').json()
        assert state['prd_markdown'], state
        assert state['calls_used'] == 0
        assert client.get(f'/api/sessions/{sid}/history').status_code == 200
        markdown = client.get(f'/api/sessions/{sid}/export?format=md')
        word = client.get(f'/api/sessions/{sid}/export?format=docx')
        assert markdown.status_code == word.status_code == 200
        assert word.content.startswith(b'PK')
        assert client.get('/api/sessions/nonexistent').status_code == 404



if __name__ == '__main__':
    exercise_archive(Path(sys.argv[1]))
