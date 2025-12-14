import numpy as np
import cv2
import pickle
import time 
import datetime

from pykinect2 import PyKinectV2
from pykinect2.PyKinectV2 import *
from pykinect2 import PyKinectRuntime



def save_frames(FILE_NAME):
    #records and saves colour and depth frames from the Kinect
    
    print("Saving colour and depth frames")
    
    # define file names
    # depthfilename = "DEPTH." + FILE_NAME +".pickle"
    # colourfilename = "COLOUR." + FILE_NAME +".pickle"
    # depthfile = open(depthfilename, 'wb')
    # colourfile = open(colourfilename, 'wb')
    
    #initialise kinect recording, and some time variables for tracking the framerate of the recordings
    kinect = PyKinectRuntime.PyKinectRuntime(PyKinectV2.FrameSourceTypes_Color | PyKinectV2.FrameSourceTypes_Depth)
    starttime = time.time()
    oldtime = 0
    i = 0
    fpsmax = 0
    fpsmin = 100
    
    # display_type = "COLOUR"
    display_type = "DEPTH"
    
    # Actual recording loop, exit by pressing escape to close the pop-up window
    while True:
        
        if kinect.has_new_depth_frame() and kinect.has_new_color_frame() :
            elapsedtime = time.time()- starttime
            if(elapsedtime> i/10):
                
                #Only for high i try evalutaing FPS or else you get some divide by 0 errors
                if i >10:
                    try:
                        fps =  1/(elapsedtime - oldtime)
                        print(fps)
                        if fps> fpsmax:
                            fpsmax= fps
                        if fps < fpsmin:
                            fpsmin = fps
    
                    except ZeroDivisionError:
                        print("Divide by zero error")
                        pass
                    
                oldtime = elapsedtime
                
                #read kinect colour and depth data (somehow the two formats below differ, think one is and one isnt ctypes)
                # depthframe = kinect.get_last_depth_frame() #data for display
                H, W = 424, 512

                depthframe = kinect.get_last_depth_frame().astype(np.uint16).reshape(H, W)
                depth_any = kinect.get_last_depth_frame() 
                a = np.asarray(depthframe)    
                print("get_last_depth_frame -> dtype, shape:", a.dtype, a.shape)
                print("min/max:", a.min(), a.max())
                print(">255:", np.count_nonzero(a > 255))
                depthframeD = kinect._depth_frame_data
                colourframe = kinect.get_last_color_frame()
                colourframeD = kinect._color_frame_data
                
                #convert depth frame from ctypes to an array so that I can save it
                depthframesaveformat = np.copy(np.ctypeslib.as_array(depthframeD, shape=(kinect._depth_frame_data_capacity.value,))) # TODO FIgure out how to solve intermittent up to 3cm differences
                # pickle.dump(depthframesaveformat, depthfile)
                
                #reformat the other depth frame format for it to be displayed on screen

                # high = (depthframe >> 8).astype(np.uint8)   # bits 15–8
                # low  = (depthframe << 8 >> 8).astype(np.uint8) # bits 7–0
                # zeros = np.zeros_like(low, dtype=np.uint8)

                # high_vis = cv2.normalize(high, None, 0, 255, cv2.NORM_MINMAX)
                # # Empilha em canais RGB
                # depth_rgb = np.dstack((high, zeros, zeros))

                
                # depth_vis = depth_to_vis(depthframe, near=100, far=150, colormap=False)
                # depth_vis = np.uint8(depth_vis)
                # np.savetxt('depth_raw.txt', depthframe, fmt='%.2f')
     
                # depthframe[depthframe>1000] = 1000
                near = 655
                far = 910
                depthframe = depthframe - near
                # depthframe = (depthframe.astype(np.float32) - near)* np.iinfo(np.uint16).max/(far-near)
                scale = np.iinfo(np.uint8).max / (far-near)
                normalized_array = depthframe.astype(np.float32) * scale
                normalized_array[normalized_array>np.iinfo(np.uint8).max]=0
           

                uint8_array = (normalized_array).astype(np.uint8)
                depthframe = uint8_array
                # depthframe = cv2.cvtColor(depthframe, cv2.COLOR_GRAY2BGR)
    
                #Reslice to remove every 4th colour value, which is superfluous
                colourframe = np.reshape(colourframe, (2073600, 4))
                colourframe = colourframe[:,0:3] 
                
                #extract then combine the RBG data
                colourframeR = colourframe[:,0]
                colourframeR = np.reshape(colourframeR, (1080, 1920))
                colourframeG = colourframe[:,1]
                colourframeG = np.reshape(colourframeG, (1080, 1920))        
                colourframeB = colourframe[:,2]
                colourframeB = np.reshape(colourframeB, (1080, 1920))
                framefullcolour = cv2.merge([colourframeR, colourframeG, colourframeB])
                # pickle.dump(framefullcolour, colourfile)
                
                # if display_type == "COLOUR":
                    
                #     #Show colour frames as they are recorded
                #     cv2.imshow('Recording KINECT Video Stream', framefullcolour)
                
                if display_type == "DEPTH":
                    
                    #show depth frames as they are recorded
                    cv2.imshow('Recording KINECT Video Stream2', depthframe)
                    # np.save('depth_sample.npy', depthframe)
                    
                
                i = i+1
    
        #end recording if the escape key (key 27) is pressed
        key = cv2.waitKey(1)
        if key == 27: break
    cv2.destroyAllWindows()
    
if __name__ == "__main__":
    currentdate = datetime.datetime.now()

    file_name = "d" + "." + str(currentdate.day) + "." + str(currentdate.month) + "."+ str(currentdate.hour) + "."+ str(currentdate.minute)
    
    #Save colour and depth frames
    save_frames(file_name)