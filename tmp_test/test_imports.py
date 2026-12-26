import sys
sys.path.insert(0, '.')

from fastapi.openapi import docs as docs_mod
from fastapi.openapi import utils as utils_mod

print("=== Test 1: Call utils_mod.get_swagger_ui_html ===")
try:
    html = utils_mod.get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Test Swagger UI",
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
        swagger_favicon_url="/static/favicon.png",
    )
    body = html.body.decode('utf-8')
    print("SUCCESS - utils_mod.get_swagger_ui_html works!")
    print("Contains CDN:", "cdn.jsdelivr.net" in body)
    print("Contains /static:", "/static" in body)
except AttributeError as e:
    print("AttributeError:", e)

print()
print("=== Test 2: Call docs_mod.get_swagger_ui_html ===")
try:
    html = docs_mod.get_swagger_ui_html(
        openapi_url="/openapi.json",
        title="Test Swagger UI",
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
        swagger_favicon_url="/static/favicon.png",
    )
    body = html.body.decode('utf-8')
    print("SUCCESS - docs_mod.get_swagger_ui_html works!")
    print("Contains CDN:", "cdn.jsdelivr.net" in body)
    print("Contains /static:", "/static" in body)
except AttributeError as e:
    print("AttributeError:", e)