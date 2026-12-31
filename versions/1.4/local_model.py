"""Optional on-device inference. No network access at inference time."""
from pathlib import Path
import os,threading
DEFAULT=Path(__file__).resolve().parent/'models'/'qwen2.5-0.5b-instruct-q4_k_m.gguf'
PATH=Path(os.getenv('ZENITH_GGUF',str(DEFAULT))).expanduser()
lock=threading.Lock()
model=None
def complete(messages,limit=256):
    global model
    with lock:
        if model is None:
            from llama_cpp import Llama
            model=Llama(model_path=str(PATH),n_ctx=4096,n_threads=4,n_threads_batch=4,
                        n_gpu_layers=0,verbose=False,seed=110)
        if not 1<=limit<=768:raise ValueError('Token limit')
        try:
            res=model.create_chat_completion(messages=messages,temperature=0,repeat_penalty=1.0,
                seed=110,max_tokens=limit)
        except ValueError as exc:
            raise ValueError('Check conversation length and format') from exc
        choice=res['choices'][0]
        return (choice['message']['content'] or '').strip(),res['usage']['total_tokens'],choice['finish_reason']
