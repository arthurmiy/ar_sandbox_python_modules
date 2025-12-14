
import configparser

import os
import sys
import urllib.parse
import webbrowser
from ctypes import windll
from typing import  Any,  Generator

import uvicorn
from encoders.encoder import Encoder
from encoders.mjpeg_encoder import MJPEGEncoder
from fastapi import (FastAPI, HTTPException)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import  StreamingResponse

from starlette.background import BackgroundTask
from starlette.concurrency import iterate_in_threadpool

from realsense_processor.pipeline_controller import PipelineController

from fastapi import FastAPI,HTTPException
import asyncio
from fastapi.responses import RedirectResponse
import urllib.parse
import os
from ctypes import windll
import sys


if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    sys.path.insert(0, sys._MEIPASS)

if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    cfg_parser = configparser.ConfigParser()
    cfg_parser.read(sys._MEIPASS+"/cfg/config.ini")
    bundle_dir = sys._MEIPASS # sys._MEIPASS is a temporary folder for PyInstaller
else:
    cfg_parser = configparser.ConfigParser()
    cfg_parser.read('./cfg/config.ini')
    bundle_dir = os.getcwd()


app = FastAPI()
streamStarted=False
channel=""



pipelineController = PipelineController()



# Prevent cors policy errors 
app.add_middleware( CORSMiddleware, allow_origins=["*"],  allow_credentials=True, allow_methods=["*"], allow_headers=["*"], )




###################################### 
# CALLBACKS
######################################


            # pipelineController.start_server(path)
          

###################################### 
# EVENT HANDLERS
######################################

@app.on_event("startup")
async def startup_event():
    await pipelineController.start_server()
    return

@app.on_event("shutdown")
async def shutdown_event():
    return


###################################### 
# POST HANDLERS
######################################


###################################### 
# GET HANDLERS
######################################


@app.get("/live")
async def live():
    global pipelineController
    """
    Returns encoded frames via chunked response based on requested method.
    """
    
    # resolve encoding solution
    encoder: Encoder = MJPEGEncoder()

    if pipelineController.last_frame==None:
        raise HTTPException(status_code=400, detail=f"Stream not started.")

    # get encoder stream with connection close handler
    stream: Generator[bytes, Any, None] = encoder.encode(pipelineController.frame_stream())
    # async def _end_stream():
    #     stream.close()

    # encode and return chunks
    return StreamingResponse(iterate_in_threadpool(stream), media_type=encoder.get_content_type(), background=BackgroundTask(stream.close))


if __name__ == "__main__":
    
    uvicorn.run(app, host="0.0.0.0", port=8081)