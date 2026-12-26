import sys
sys.path.insert(0, 'C:/Users/Williams/Documents/WhatsApp-Responder')

from fastapi.openapi import docs as docs_mod
from fastapi.openapi import utils as utils_mod

print("Testing get_swagger_ui_html...")
print("docs_mod has it:", hasattr(docs_mod, 'get_swagger_ui_html'))
print("utils_mod has it:", hasattr(utils_mod, 'get_swagger_ui_html'))

# Try calling it
html = docs_mod.get_swagger_ui_html(
    openapi_url="/openapi.json",
    title="Test Swagger UI",
    swagger_js_url="/static/swagger-ui-bundle.js",
    swagger_css_url="/static/swagger-ui.css",
    swagger_favicon_url="/static/favicon.png",
)
print("HTML length:", len(html.body))
body = html.body.decode('utf-8')
print("HTML contains CDN:", "cdn.jsdelivr.net" in body)
print("HTML contains local path:", "/static" in body)
print("--- First 500 chars of HTML ---")
print(body[:500])