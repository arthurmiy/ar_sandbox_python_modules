import asyncio
from asyncio import Task, Event
from typing import Any,  Generator
import numpy as np
import cv2
from time import time
import os
import sys
from pykinect2 import PyKinectV2
from pykinect2.PyKinectV2 import *
from pykinect2 import PyKinectRuntime

H, W = 424, 512
near = 655
far = 910


class PipelineController:
    def __init__(self):
        self.processor_task: Task = None
        # parabeter should_run stores boolean value that continues or stops _runner
        # task declaration
        self.loop = None  # vamos registrar depois
        self.server_task: Task
        self.path = None
        self.last_frame=None
        self.last_sent=None
        self.frame_sent = asyncio.Event()

    async def start_server(self):
        
        # if time() - self.last_stop > 1: 
        try:
            self.loop =asyncio.get_running_loop()
            self.frame_sent = asyncio.Event()
            self.frame_sent.clear()
            self.server_task = self.loop.create_task(self._runner())
        except:
            try:
                self.server_task.cancel()
            except:
                print("err")
        
    async def _runner(self) -> None:
        kinect = PyKinectRuntime.PyKinectRuntime(PyKinectV2.FrameSourceTypes_Color | PyKinectV2.FrameSourceTypes_Depth)
        
        print("loop", self.loop)

        while True:
            try:
                if kinect.has_new_depth_frame() and kinect.has_new_color_frame() :                               
                    depthframe = kinect.get_last_depth_frame().astype(np.uint16).reshape(H, W)
                    depthframe = depthframe - near
                    scale = np.iinfo(np.uint8).max / (far-near)
                    normalized_array = depthframe.astype(np.float32) * scale
                    normalized_array[normalized_array>np.iinfo(np.uint8).max]=0
                    depthframe = (normalized_array).astype(np.uint8)
                    # 👇 Flip horizontal (1 = horizontal, 0 = vertical, -1 = ambos)
                    depthframe = cv2.flip(depthframe, 1)
                    ret, jpeg = cv2.imencode('.jpg', depthframe)
                    self.last_frame = jpeg.tobytes()
                    self.frame_sent.clear()
                    

                    await asyncio.wait_for(self.frame_sent.wait(), timeout=5.0)

            except Exception as e:
                # captura erro por iteração, loga e continua (ou dê raise se quiser parar)
                print("Erro no loop do _runner (iteracao)", e)
                await asyncio.sleep(0)  # evita loop quente em erro

        # cv2.destroyAllWindows()



    def unblock(self) -> None:
        self.frame_sent.set()


    def frame_stream(self) -> Generator[bytes, Any, None]:
        """
        Frame generator with variable framerate.
        """

        # yield frames until generator is closed
        try:

            while True:

                yield self.last_frame
                self.last_sent = self.last_frame
                if self.loop and self.loop.is_running():
                    self.loop.call_soon_threadsafe(self.unblock)
                    
                else:
                    print("⚠️ loop não registrado ou parado")

        except GeneratorExit:
            pass

    