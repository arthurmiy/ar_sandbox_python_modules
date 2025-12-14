import asyncio
from asyncio import Task, Event
from typing import Any, Generator, Optional
import numpy as np
import cv2
from time import time
import os
import sys
import pyrealsense2 as rs 

# Resolução típica do L515 para profundidade (padrão Intel)
H, W = 480, 640   # ou 768, 1024 dependendo da config que você usar

# near e far em METROS
near_m = 0.82   # ~65 cm
far_m  = 0.910   # ~91 cm


class PipelineController:
    def __init__(self):
        self.processor_task: Optional[Task] = None
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.server_task: Optional[Task] = None
        self.path = None
        self.last_frame = None
        self.last_sent = None
        self.frame_sent: Event = asyncio.Event()

    async def start_server(self):
        """
        Inicia o _runner em um task no event loop atual.
        Compatível com Python 3.6+ (sem asyncio.get_running_loop()).
        """
        # Tenta pegar o loop "rodando" (3.7+) se existir,
        # senão cai pro get_event_loop() (3.6)
        try:
            get_running_loop = getattr(asyncio, "get_running_loop", None)
            if get_running_loop is not None:
                loop = get_running_loop()
            else:
                loop = asyncio.get_event_loop()
        except RuntimeError:
            # Caso não tenha loop associado, criamos/pegamos um
            loop = asyncio.get_event_loop()

        self.loop = loop
        self.frame_sent = asyncio.Event()
        self.frame_sent.clear()

        # Se já existir um servidor rodando, cancela
        if self.server_task is not None and not self.server_task.done():
            self.server_task.cancel()

        # No Python 3.6 loop.create_task já existe
        self.server_task = self.loop.create_task(self._runner())

    async def _runner(self) -> None:
        # --- Inicializa RealSense ---
        pipeline = rs.pipeline()
        config = rs.config()

        config.enable_stream(
            rs.stream.depth,
            W, H,
            rs.format.z16,
            30
        )

        profile = pipeline.start()

        print("loop", self.loop)

        depth_sensor = profile.get_device().first_depth_sensor()
        depth_scale = depth_sensor.get_depth_scale()
        print(f"Depth scale: {depth_scale} m/unidade")

        print("loop", self.loop)

        try:
            while True:
                try:
                    frames = pipeline.wait_for_frames()
                    depth_frame = frames.get_depth_frame()
                    if not depth_frame:
                        await asyncio.sleep(0)
                        continue

                    depth_image = np.asanyarray(depth_frame.get_data())

                    depth_m = depth_image * depth_scale
                    depth_m = np.clip(depth_m, near_m, far_m)

                    norm = (depth_m - near_m) / (far_m - near_m)
                    norm = (norm * 255.0).astype(np.uint8)

                    norm = cv2.flip(norm, 1)

                    ret, jpeg = cv2.imencode('.jpg', norm)
                    if not ret:
                        continue

                    self.last_frame = jpeg.tobytes()
                    self.frame_sent.clear()

                    # Espera alguém consumir o frame via frame_stream()
                    await asyncio.wait_for(self.frame_sent.wait(), timeout=5.0)

                except asyncio.TimeoutError:
                    # Ninguém consumiu em 5s — só continua
                    continue
                except Exception as e:
                    print("Erro no loop do _runner (iteracao):", e)
                    await asyncio.sleep(0)  # evita loop quente em erro
        finally:
            # Garante que o pipeline é parado ao sair
            pipeline.stop()

    def unblock(self) -> None:
        self.frame_sent.set()

    def frame_stream(self) -> Generator[bytes, Any, None]:
        """
        Frame generator with variable framerate.
        Chamado normalmente por outra thread (ex: servidor HTTP).
        """

        try:
            while True:
                yield self.last_frame
                self.last_sent = self.last_frame

                if self.loop and self.loop.is_running():
                    # Acorda o _runner de maneira thread-safe
                    self.loop.call_soon_threadsafe(self.unblock)
                else:
                    print("⚠️ loop não registrado ou parado")
        except GeneratorExit:
            pass