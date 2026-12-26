from fastapi import FastAPI
from fastapi.openapi import docs, utils
import inspect

# Check what get_redoc_html looks like
if hasattr(utils, 'get_redoc_html'):
    sig = inspect.signature(utils.get_redoc_html)
    print("get_redoc_html params:", list(sig.parameters.keys()))
else:
    print("get_redoc_html not found in utils")

# Check FastAPI openapi docs module for redoc
import fastapi.openapi.docs as docs_mod
print([x for x in dir(docs_mod) if not x.startswith("_")])