"""Local API: cd to the repo root, then  /home/usr/venvs/midi/bin/python -B -m uvicorn phase5_voice.f3.api:app --host 127.0.0.1 --port 8765
POST /synthesize {text, valence?, arousal?, focus?, focus_index?, style?} -> {wav, plan}. One request at a time."""
import threading
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from phase5_voice.f3.synth import synthesize
app = FastAPI(title='Voice MVP (local, research use)'); _lock = threading.Lock()


class Req(BaseModel):
    text: str = Field(min_length=1, max_length=400)
    valence: float = Field(0.0, ge=-1, le=1)
    arousal: float = Field(0.0, ge=-1, le=1, description='Not guessed from the text; 0 is neutral')
    focus: str | None = None
    focus_index: int | None = Field(None, ge=0)
    style: str | None = None


@app.post('/synthesize')
def post(r: Req):
    with _lock:
        try:
            return synthesize(r.text, r.valence, r.arousal, r.focus, r.style, r.focus_index)
        except ValueError as e:
            raise HTTPException(422, str(e))
