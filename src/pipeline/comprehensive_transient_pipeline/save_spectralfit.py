import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import os
import subprocess
import time
import warnings
import yaml
from typing import Any

from matplotlib.lines import Line2D

EXTERNAL_PYTHON = "/home/gamma/envs/cosipy/bin/python"

def build_spectral_fit(cosipy_yaml_input,lib_dir,modeltoplot):
    # save PDFs for spectral fits
    import cosipy
    from cosipy.pipeline.task.task import cosi_bindata
    from PIL import Image,ImageDraw,ImageFont
    import os
    import re
    import math
    import sys
    import h5py

    sys.path.append(lib_dir)
    from funzioni_comuni import read_cosi_ts_detect,read_base_pipeline_params,read_spectral_fit_info,read_trigger_content_multiple_yaml
    
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    threshold_TS=full_config["general_pipeline_config"]["ts_threshold"]
  
    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)

    # read and sort TSMap hdf5 fitting results
    nameFiles_fit_sorted = read_hdf5_sort(directory_output+'timescan/','TSMap_',str(modeltoplot))
    nameFiles_fit_external_sorted = read_hdf5_sort(directory_output,'results_TSMap_',str(modeltoplot))
    nameFiles_fit_sorted.extend(nameFiles_fit_external_sorted)

    pages = []
    timeFiles = []
    # read and sort TSMap pngs
    pngs_sorted = read_png_sort(directory_output+'timescan/',"raw_spectrum_TSMap_",str(modeltoplot))
    # read png for external trigger
    for t in range(len(externalTrigger_start)):
        time_start=str(int(externalTrigger_start[t]))
        pngs_sorted.append(directory_output+'raw_spectrum_TSMap_'+modeltoplot+'_'+str(time_start)+'.png')

    # sorts file names according on time string
    for name in nameFiles_fit_sorted:
        num = re.findall(r"\d+", name)[-2]
        timeFiles.append(num)

    frame_numtot=len(pngs_sorted)
    frame_numtot_external=len(externalTrigger_start)
    num_fitmodels=len(nameFiles_fit_external_sorted)

    frameNum=0
    # writes stuff on the TSMap png
    for path in pngs_sorted:
        img = Image.open(path)
        txt = Image.new("RGBA", img.size)
        
        font = ImageFont.truetype("DejaVuSans.ttf", 10)
        font2 = ImageFont.truetype("DejaVuSans.ttf", 9)
        font3 = ImageFont.truetype("DejaVuSans.ttf", 20)

        draw = ImageDraw.Draw(txt)
        draw.text((600, 30),str(modeltoplot) ,font=font3,fill=(255, 0, 0, 255))
        # first the scan part
        if frameNum<frame_numtot-frame_numtot_external:

            name_var,value_var,errneg_var,errpos_var,unit_var,name_file = read_spectral_fit_info(frameNum,directory_output+'timescan/','TSMap_'+modeltoplot)
            draw.text((0, 0),'TSMap scan ',font=font3,fill=(255, 0, 0, 255))
            draw.text((90, 70),'Time start= ' + str(timeFiles[frameNum]) + ' s' ,font=font2,fill=(0, 0, 0, 255))
            if len(value_var)==1:
                draw.text((90, 200),'Fit not converging! ',font=font2,fill=(255, 0, 0, 255))
                
            for uu in range(len(value_var)):
                draw.text((90, 100+uu*20),str(name_var[uu].decode("utf-8")[-15:]) + ' = ' ,font=font2,fill=(0, 0, 0, 255))
                draw.text((200, 100+uu*20),str(math.trunc(value_var[uu]*1000)/1000) + ' (' + str(math.trunc(errneg_var[uu]*10000)/10000) + ',' + str(math.trunc(errpos_var[uu]*10000)/10000) + ')' ,font=font2,fill=(0, 0, 0, 255))
                draw.text((320, 100+uu*20),str(unit_var[uu].decode("utf-8")) ,font=font2,fill=(0, 0, 0, 255))

        else: # and then the external trigger part
            numIndex=int(frameNum-(frame_numtot-frame_numtot_external))
            print(numIndex)

            name_var,value_var,errneg_var,errpos_var,unit_var,name_file = read_spectral_fit_info(numIndex,directory_output,'TSMap_'+modeltoplot)
            draw.text((0, 0),'TSMap external trigger',font=font3,fill=(255, 0, 0, 255))
            draw.text((500, 100),'External trigger number '+str(numIndex),font=font,fill=(0, 0, 0, 255))
            draw.text((100, 110),'External start='+str(externalTrigger_start[numIndex])+' s',font=font2,fill=(255, 0, 0, 255))
            draw.text((100, 130),'External stop='+str(externalTrigger_stop[numIndex])+' s',font=font2,fill=(255, 0, 0, 255))
            if len(value_var)==1:
                draw.text((90, 200),'Fit not converging! ',font=font2,fill=(255, 0, 0, 255))

            for uu in range(len(value_var)):
                draw.text((90, 150+uu*20),str(name_var[uu].decode("utf-8")[-15:]) + ' = ' ,font=font2,fill=(0, 0, 0, 255))
                draw.text((200, 150+uu*20),str(math.trunc(value_var[uu]*1000)/1000) + ' (' + str(math.trunc(errneg_var[uu]*10000)/10000) + ',' + str(math.trunc(errpos_var[uu]*10000)/10000) + ')' ,font=font2,fill=(0, 0, 0, 255))
                draw.text((320, 150+uu*20),str(unit_var[uu].decode("utf-8")) ,font=font2,fill=(0, 0, 0, 255))

        out = Image.alpha_composite(img, txt)

        pages.append(out.convert("RGB"))
        frameNum+=1

    name_varCNN,value_varCNN,errneg_varCNN,errpos_varCNN,unit_varCNN,name_file = read_spectral_fit_info(0,directory_output+'timescan/','CNN_'+modeltoplot)
    print('CNN fit results. Scan file ',name_file)
    # writes stuff on the CNN png; scan
    for f in os.listdir(directory_output+'timescan/'):
        if f.lower().endswith(".png") and "raw_spectrum_CNN_"+str(modeltoplot) in f and "ext" not in f:
            num = re.findall(r"\d+", directory_output+'timescan/'+ f)[-1]
            img = Image.open(directory_output+'timescan/'+ f)
            txt = Image.new("RGBA", img.size)
            font = ImageFont.truetype("DejaVuSans.ttf", 10)

            font3 = ImageFont.truetype("DejaVuSans.ttf", 20)
            draw = ImageDraw.Draw(txt)
            draw.text((0, 0),'CNN trigger scan' ,font=font3,fill=(255, 0, 0, 255))
            draw.text((500, 70),str(modeltoplot) ,font=font3,fill=(255, 0, 0, 255))
            draw.text((500, 100),'Trigger at '+str(num)+' s',font=font,fill=(0, 0, 0, 255))
            
            for uu in range(len(value_varCNN)):
                draw.text((90, 150+uu*20),str(name_varCNN[uu].decode("utf-8")[-15:]) + ' = ' ,font=font2,fill=(0, 0, 0, 255))
                draw.text((200, 150+uu*20),str(math.trunc(value_varCNN[uu]*1000)/1000) + ' (' + str(math.trunc(errneg_varCNN[uu]*10000)/10000) + ',' + str(math.trunc(errpos_varCNN[uu]*10000)/10000) + ')' ,font=font2,fill=(0, 0, 0, 255))
                draw.text((320, 150+uu*20),str(unit_varCNN[uu].decode("utf-8")) ,font=font2,fill=(0, 0, 0, 255))

            out = Image.alpha_composite(img, txt)
            pages.append(out.convert("RGB"))

    for t in range(len(externalTrigger_start)):
        name_varCNN,value_varCNN,errneg_varCNN,errpos_varCNN,unit_varCNN,name_file = read_spectral_fit_info(t,directory_output,'CNN_'+modeltoplot+'_ext')
        print('CNN fit results. External fit ',name_file)
        # writes stuff on the CNN png; external
        for f in os.listdir(directory_output):
            if f.lower().endswith(".png") and "raw_spectrum_CNN_"+str(modeltoplot) in f and "ext_"+str(t) in f:
                num = re.findall(r"\d+", directory_output+ f)[-1]
                img = Image.open(directory_output+ f)
                txt = Image.new("RGBA", img.size)
                font = ImageFont.truetype("DejaVuSans.ttf", 10)
                
                font3 = ImageFont.truetype("DejaVuSans.ttf", 20)
                draw = ImageDraw.Draw(txt)
                draw.text((0, 0),'CNN trigger external' ,font=font3,fill=(255, 0, 0, 255))
                draw.text((500, 70),str(modeltoplot) ,font=font3,fill=(255, 0, 0, 255))
                draw.text((500, 100),'External trigger number '+str(num),font=font,fill=(0, 0, 0, 255))
                draw.text((100, 110),'External start='+str(externalTrigger_start[t])+' s',font=font2,fill=(255, 0, 0, 255))
                draw.text((100, 130),'External stop='+str(externalTrigger_stop[t])+' s',font=font2,fill=(255, 0, 0, 255))

                for uu in range(len(value_varCNN)):
                    draw.text((90, 150+uu*20),str(name_varCNN[uu].decode("utf-8")[-15:]) + ' = ' ,font=font2,fill=(0, 0, 0, 255))
                    draw.text((200, 150+uu*20),str(math.trunc(value_varCNN[uu]*1000)/1000) + ' (' + str(math.trunc(errneg_varCNN[uu]*10000)/10000) + ',' + str(math.trunc(errpos_varCNN[uu]*10000)/10000) + ')' ,font=font2,fill=(0, 0, 0, 255))
                    draw.text((320, 150+uu*20),str(unit_varCNN[uu].decode("utf-8")) ,font=font2,fill=(0, 0, 0, 255))

                out = Image.alpha_composite(img, txt)
                pages.append(out.convert("RGB"))

     
    pages[0].save(
        directory_output+'raw_spectrum_'+modeltoplot+'_sequence.pdf',
        save_all=True,
        resolution=200.0,
        format="PDF",
        append_images=pages[1:])


def read_hdf5_sort(directory_output,base_string,modeltoplot):
    # read and sort hdf5
    import re
    nameFiles_fit = []
    for f in os.listdir(directory_output):
        if f.lower().endswith(".h5") and base_string+str(modeltoplot) in f:
            fileName=directory_output + f
            nameFiles_fit.append(fileName)
            print(f)
            
    nameFiles_fit_sorted = sorted(
        nameFiles_fit,
        key=lambda f: int(re.findall(r'\d+', f)[-2])
    )
    return nameFiles_fit_sorted

def read_png_sort(directory_output,base_string,modeltoplot):
    import re
    
    # read and sort png
    pngs1 = []
    for f in os.listdir(directory_output):
        if f.lower().endswith(".png") and base_string+str(modeltoplot) in f:
            pngs1.append(directory_output+ f)
            print(f)

    pngs_sorted = sorted(
        pngs1,
        key=lambda f: int(re.findall(r'\d+', f)[-1])
    )
    return pngs_sorted
