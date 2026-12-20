from fastapi import FastAPI, UploadFile, File
from typing import Annotated

app = FastAPI()

@app.post("/test")
async def test_upload(
    files: Annotated[list[UploadFile], File()]
):
    return {"count": len(files)}