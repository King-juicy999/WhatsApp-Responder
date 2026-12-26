from fastapi.openapi import docs as docs_mod
import inspect

sig = inspect.signature(docs_mod.get_swagger_ui_html)
print("get_swagger_ui_html parameters:")
for name, param in sig.parameters.items():
    default = param.default
    default_str = str(default) if default is not None else "None"
    print(f"  {name}: {default_str} (type: {type(default).__name__})")

print()
# Also check redoc
if hasattr(docs_mod, 'get_redoc_html'):
    sig2 = inspect.signature(docs_mod.get_redoc_html)
    print("get_redoc_html parameters:")
    for name, param in sig2.parameters.items():
        default = param.default
        default_str = str(default) if default is not None else "None"
        print(f"  {name}: {default_str} (type: {type(default).__name__})")