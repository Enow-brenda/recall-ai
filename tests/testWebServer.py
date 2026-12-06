def testAppPagesServeIndexWithoutCaching(client):
    for path in ("/", "/chat", "/chat/some-id", "/settings", "/privacy"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert '<div id="root">' in response.text
        assert response.headers["cache-control"] == "no-cache"


def testBuildFilesAreServedAsIs(client):
    response = client.get("/favicon.svg")
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/svg+xml"


def testUnknownApiPathIsJson404NotTheApp(client):
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    assert response.json()["success"] is False


def testPathsCannotEscapeTheBuildFolder(client):
    response = client.get("/../../pyproject.toml")
    assert "[project]" not in response.text


def testHealth(client):
    assert client.get("/api/health").json()["success"] is True


def testInstallableAppFilesAreServedFresh(client):
    manifest = client.get("/manifest.webmanifest")
    assert manifest.status_code == 200 and manifest.json()["start_url"] == "/chat"
    assert manifest.headers["cache-control"] == "no-cache"
    worker = client.get("/sw.js")
    assert "javascript" in worker.headers["content-type"] and worker.headers["cache-control"] == "no-cache"
    assert client.get("/icons/icon-512.png").headers["content-type"] == "image/png"
