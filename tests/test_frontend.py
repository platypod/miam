from helpers import client


async def test_unknown_files_and_paths_outside_the_frontend(app):
    browser = client(app)
    for path in ("/api/nope", "/assets/old-version.js"):
        assert (await browser.get(path)).status_code == 404
    for path in ("/..%2f..%2fsrc%2fconfig.py", "/%2e%2e/%2e%2e/requirements.txt", "/%2fetc%2fpasswd"):
        body = (await browser.get(path)).text
        assert "SECRET_KEY" not in body and "fastapi" not in body and "root:" not in body
