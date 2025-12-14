import numpy as np
import cv2
import pickle
import time 
import datetime

from pykinect2 import PyKinectV2
from pykinect2.PyKinectV2 import *
from pykinect2 import PyKinectRuntime

H, W = 424, 512
near = 655
far = 910

def startKinect():
    #initialise kinect recording, and some time variables for tracking the framerate of the recordings
    kinect = PyKinectRuntime.PyKinectRuntime(PyKinectV2.FrameSourceTypes_Color | PyKinectV2.FrameSourceTypes_Depth)
    while True:
        if kinect.has_new_depth_frame() and kinect.has_new_color_frame() :                               
                depthframe = kinect.get_last_depth_frame().astype(np.uint16).reshape(H, W)
                depthframe = depthframe - near
                scale = np.iinfo(np.uint8).max / (far-near)
                normalized_array = depthframe.astype(np.float32) * scale
                normalized_array[normalized_array>np.iinfo(np.uint8).max]=0
                depthframe = (normalized_array).astype(np.uint8)
                cv2.imshow('Recording KINECT Video Stream2', depthframe)
        key = cv2.waitKey(1)
        if key == 27: break
    cv2.destroyAllWindows()
    
if __name__ == "__main__":    
    #Save colour and depth frames
    startKinect()