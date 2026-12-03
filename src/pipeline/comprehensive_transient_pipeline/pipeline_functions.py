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

def build_pdf_file(cosipy_yaml_input,lib_dir):
    import cosipy
    from cosipy.pipeline.task.task import cosi_bindata
    from PIL import Image,ImageDraw,ImageFont
    import os
    import re
    import math
    import sys
    sys.path.append(lib_dir)
    from funzioni_comuni import read_cosi_ts_detect,read_base_pipeline_params,read_trigger_content_multiple_yaml,read_anomaly_detection_config
    
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    threshold_TS=full_config["general_pipeline_config"]["ts_threshold"]
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]

    full_config2 = Configurator.open(anomaly_config)
    input_file_name = full_config2["input_file"]
    model_file = full_config2["model_file"]
    resolutionImage = full_config2["resolution_angle"]
    out_file = full_config2["file_out"]
    
    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)
    
    # read max TS on single scan intervals 
    maxumumTS_all = []
    maxumum_l = []
    maxumum_b = []
    nameFiles_TS = []
    timeFiles = []
    for f in os.listdir(directory_output+'timescan/'):
        if f.lower().endswith(".txt"):
            fileName=directory_output+'timescan/'+ f
            nameFiles_TS.append(fileName)
            print(f)

    nameFiles_TS_sorted = sorted(
        nameFiles_TS,
        key=lambda f: int(re.findall(r'\d+', f)[-1])
    )
    
    for name in nameFiles_TS_sorted:
        num = re.findall(r"\d+", name)[-1]
        measured_l_tmp,measured_b_tmp,error_coo_tmp,maxumumTS_tmp=read_cosi_ts_detect(name)
        maxumumTS_all.append(maxumumTS_tmp)
        timeFiles.append(num)
        maxumum_l.append(measured_l_tmp)
        maxumum_b.append(measured_b_tmp)
    
    pages = []
    pngs = []
    # read png for scan 
    for f in os.listdir(directory_output+'timescan/'):
        if f.lower().endswith(".png") and "raw_ts" in f:
            pngs.append(directory_output+'timescan/'+ f)
            print(f)

    pngs_sorted = sorted(
        pngs,
        key=lambda f: int(re.findall(r'\d+', f)[-1])
    )
    # read png for external trigger
    for t in range(len(externalTrigger_start)):
        time_start=str(int(externalTrigger_start[t]))
        pngs_sorted.append(directory_output+'raw_ts_'+time_start+'.png')
    
    frame_numtot=len(pngs_sorted)
    frame_numtot_external=len(externalTrigger_start)
    print(frame_numtot,frame_numtot_external)

    # light_curve.png
    img_curve = Image.open(directory_output+'light_curve.png')
    txt_curve = Image.new("RGBA", img_curve.size)
    imgsize_curve=img_curve.size
    font_curve = ImageFont.truetype("DejaVuSans.ttf", 40)
    draw_curve = ImageDraw.Draw(txt_curve)
    draw_curve.text((20, 0),'Light curve ',font=font_curve,fill=(0, 0, 0, 255))
    out_curve = Image.alpha_composite(img_curve, txt_curve)
    pages.append(out_curve.convert("RGB"))
    
    imgsize=0
    frameNum=0
    for path in pngs_sorted:
        img = Image.open(path)
        txt = Image.new("RGBA", img.size)
        imgsize=img.size
        
        font = ImageFont.truetype("DejaVuSans.ttf", 40)
        font2 = ImageFont.truetype("DejaVuSans.ttf", 30)
        font3 = ImageFont.truetype("DejaVuSans.ttf", 60)

        draw = ImageDraw.Draw(txt)
        if frameNum<frame_numtot-frame_numtot_external:

            draw.text((20, 0),'Frame '+str(frameNum) ,font=font,fill=(0, 0, 0, 255))
            draw.text((20, 40),'Time start= ' + str(timeFiles[frameNum]) + ' s' ,font=font2,fill=(0, 0, 0, 255))
            draw.text((20, 80),'Max TS='+str(math.trunc(maxumumTS_all[frameNum]*10)/10),font=font2,fill=(0, 0, 0, 255))
            draw.text((20, 120),'Max l='+str(math.trunc(maxumum_l[frameNum]*10)/10)+' deg',font=font2,fill=(0, 0, 0, 255))
            draw.text((20, 160),'Max b='+str(math.trunc(maxumum_b[frameNum]*10)/10)+' deg',font=font2,fill=(0, 0, 0, 255))
            
        else:
            numIndex=int(frameNum-(frame_numtot-frame_numtot_external))
            print(numIndex)
            measured_l,measured_b,error_coo,maxumumTS=read_cosi_ts_detect(directory_output+'cosi-tsdetect_'+str(int(externalTrigger_start[numIndex]))+'.txt')
            draw.text((20, 0),'External trigger',font=font3,fill=(255, 0, 0, 255))# TRUE????????????????????? Existing?
            draw.text((20, 80),'Max TS='+str(math.trunc(maxumumTS*10)/10),font=font2,fill=(0, 0, 0, 255))
            draw.text((20, 120),'Max l='+str(math.trunc(measured_l*10)/10)+' deg',font=font2,fill=(0, 0, 0, 255))
            draw.text((20, 160),'Max b='+str(math.trunc(measured_b*10)/10)+' deg',font=font2,fill=(0, 0, 0, 255))
            draw.text((1100, 60),'External start='+str(int(externalTrigger_start[numIndex]))+' s',font=font2,fill=(255, 0, 0, 255))
            draw.text((1100, 100),'External stop='+str(int(externalTrigger_stop[numIndex]))+' s',font=font2,fill=(255, 0, 0, 255))

        out = Image.alpha_composite(img, txt)
        pages.append(out.convert("RGB"))
        frameNum+=1
    
    ## read anomaly detection trigg
    # Add anomaly detection info to output
    startAnomaly=-1
    stopAnomaly=-1
    maxAnomaly=-1
    
    f_anomaly_trigg=open(directory_output+out_file)
    content_anomaly = f_anomaly_trigg.read().splitlines()
    for line_anomaly_tot in content_anomaly:
        line_anomaly=line_anomaly_tot.split()
        if line_anomaly[0]=="t_start,":
            startAnomaly=int(line_anomaly[3])
            maxAnomaly=int(line_anomaly[4])
            stopAnomaly=int(line_anomaly[5])
            
    font_anomaly = ImageFont.truetype("DejaVuSans.ttf", 20)
    img_anomaly = Image.open(directory_output+'loss_curve.png')
    txt_anomaly = Image.new("RGBA", img_anomaly.size)
    draw_anomaly = ImageDraw.Draw(txt_anomaly)
    if startAnomaly>0:
        draw_anomaly.text((50, 50),'Start anomaly '+str(startAnomaly)+' s',font=font_anomaly,fill=(255, 0, 0, 255))
        draw_anomaly.text((50, 100),'Stop anomaly '+str(stopAnomaly)+' s',font=font_anomaly,fill=(255, 0, 0, 255))
    else:
        draw_anomaly.text((40, 50),'No anomaly detected! ',font=font_anomaly,fill=(255, 0, 0, 255))

    out_anomaly = Image.alpha_composite(img_anomaly, txt_anomaly)
    out_anomaly=out_anomaly.resize(imgsize)
    pages.append(out_anomaly.convert("RGB"))

    img_anomaly4 = Image.open(directory_output+'imageLoss_GalCoord_rot.png')
    txt_anomaly4 = Image.new("RGBA", img_anomaly4.size)
    out_anomaly4 = Image.alpha_composite(img_anomaly4, txt_anomaly4)
    draw_anomaly4 = ImageDraw.Draw(txt_anomaly4)
    draw_anomaly4.text((0, 0),'Anomaly detection loss projected',font=font_anomaly,fill=(255, 0, 0, 255))
    out_anomaly4 = Image.alpha_composite(img_anomaly4, txt_anomaly4)
    out_anomaly4=out_anomaly4.resize(imgsize)
    pages.append(out_anomaly4.convert("RGB"))
    
    img_anomaly5 = Image.open(directory_output+'CNNSignal.png')
    txt_anomaly5 = Image.new("RGBA", img_anomaly5.size)
    out_anomaly5 = Image.alpha_composite(img_anomaly5, txt_anomaly5)
    draw_anomaly5 = ImageDraw.Draw(txt_anomaly5)
    draw_anomaly5.text((10, 10),'CNN output',font=font_anomaly,fill=(255, 0, 0, 255))
    out_anomaly5 = Image.alpha_composite(img_anomaly5, txt_anomaly5)
    out_anomaly5=out_anomaly5.resize(imgsize)

    pages.append(out_anomaly5.convert("RGB"))

    font22 = ImageFont.truetype("DejaVuSans.ttf", 13)
    font_anomaly_2 = ImageFont.truetype("DejaVuSans.ttf", 15)
    for t in range(len(externalTrigger_start)):
        img_anomaly_ext = Image.open(directory_output+'imageLoss_GalCoord_rot_'+str(int(t))+'.png')
        txt_anomaly_ext = Image.new("RGBA", img_anomaly_ext.size)
        out_anomaly_ext = Image.alpha_composite(img_anomaly_ext, txt_anomaly_ext)
        draw_anomaly_ext = ImageDraw.Draw(txt_anomaly_ext)
        draw_anomaly_ext.text((10, 10),'Anomaly detection loss projected. External trigger '+str(t),font=font_anomaly_2,fill=(255, 0, 0, 255))
        draw_anomaly_ext.text((320, 40),'External start='+str(int(externalTrigger_start[t]))+' s',font=font22,fill=(255, 0, 0, 255))
        draw_anomaly_ext.text((320, 60),'External stop='+str(int(externalTrigger_stop[t]))+' s',font=font22,fill=(255, 0, 0, 255))
        out_anomaly_ext = Image.alpha_composite(img_anomaly_ext, txt_anomaly_ext)
        out_anomaly_ext=out_anomaly_ext.resize(imgsize)
        pages.append(out_anomaly_ext.convert("RGB"))

    for t in range(len(externalTrigger_start)):
        img_anomaly_ext2 = Image.open(directory_output+'CNNSignal_ext'+str(int(t))+'.png')
        txt_anomaly_ext2 = Image.new("RGBA", img_anomaly_ext2.size)
        out_anomaly_ext2 = Image.alpha_composite(img_anomaly_ext2, txt_anomaly_ext2)
        draw_anomaly_ext2 = ImageDraw.Draw(txt_anomaly_ext2)
        draw_anomaly_ext2.text((10, 10),'CNN output. External trigger '+str(t),font=font_anomaly_2,fill=(255, 0, 0, 255))
        draw_anomaly_ext2.text((320, 40),'External start='+str(int(externalTrigger_start[t]))+' s',font=font22,fill=(255, 0, 0, 255))
        draw_anomaly_ext2.text((320, 60),'External stop='+str(int(externalTrigger_stop[t]))+' s',font=font22,fill=(255, 0, 0, 255))
        out_anomaly_ext2 = Image.alpha_composite(img_anomaly_ext2, txt_anomaly_ext2)
        out_anomaly_ext2=out_anomaly_ext2.resize(imgsize)
        pages.append(out_anomaly_ext2.convert("RGB"))
        
    pages[0].save(
        directory_output+'maps_sequence.pdf',
        save_all=True,
        resolution=200.0,
        format="PDF",
        append_images=pages[1:])


def build_spectral_fit(cosipy_yaml_input,lib_dir,modeltoplot):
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
    
    nameFiles_fit = []
    for f in os.listdir(directory_output+'timescan/'):
        if f.lower().endswith(".h5") and 'TSMap_'+str(modeltoplot) in f:
            fileName=directory_output+'timescan/'+ f
            nameFiles_fit.append(fileName)
            print(f)
            
    nameFiles_fit_sorted = sorted(
        nameFiles_fit,
        key=lambda f: int(re.findall(r'\d+', f)[-2])
    )
        
    nameFiles_fit_external = []
    for f in os.listdir(directory_output):
        if f.lower().endswith(".h5") and 'results_TSMap_'+str(modeltoplot) in f:
            fileName=directory_output+ f
            nameFiles_fit_external.append(fileName)
            print(f)
            
    nameFiles_fit_external_sorted = sorted(
        nameFiles_fit_external,
        key=lambda f: int(re.findall(r'\d+', f)[-2])
    )

    for list_tmp in nameFiles_fit_external_sorted:
        nameFiles_fit_sorted.append(list_tmp)
    
    pages = []
    pngs1 = []
    timeFiles = []
    # read png for scan 
    for f in os.listdir(directory_output+'timescan/'):
        if f.lower().endswith(".png") and "raw_spectrum_TSMap_"+str(modeltoplot) in f:
            pngs1.append(directory_output+'timescan/'+ f)
            print(f)

    pngs_sorted = sorted(
        pngs1,
        key=lambda f: int(re.findall(r'\d+', f)[-1])
    )
    # read png for external trigger
    for t in range(len(externalTrigger_start)):
        time_start=str(int(externalTrigger_start[t]))
        pngs_sorted.append(directory_output+'raw_spectrum_TSMap_'+modeltoplot+'_'+str(time_start)+'.png')

    for name in nameFiles_fit_sorted:
        num = re.findall(r"\d+", name)[-2]
        timeFiles.append(num)

    frame_numtot=len(pngs_sorted)
    frame_numtot_external=len(externalTrigger_start)
    num_fitmodels=len(nameFiles_fit_external_sorted)

    frameNum=0
    
    for path in pngs_sorted:
        img = Image.open(path)
        txt = Image.new("RGBA", img.size)
        
        font = ImageFont.truetype("DejaVuSans.ttf", 10)
        font2 = ImageFont.truetype("DejaVuSans.ttf", 9)
        font3 = ImageFont.truetype("DejaVuSans.ttf", 20)

        draw = ImageDraw.Draw(txt)
        draw.text((600, 30),str(modeltoplot) ,font=font3,fill=(255, 0, 0, 255))

        if frameNum<frame_numtot-frame_numtot_external:

            name_var,value_var,errneg_var,errpos_var,unit_var = read_spectral_fit_info(frameNum,directory_output+'timescan/','TSMap_'+modeltoplot)

            draw.text((90, 70),'Time start= ' + str(timeFiles[frameNum]) + ' s' ,font=font2,fill=(0, 0, 0, 255))
            if len(value_var)==1:
                draw.text((90, 200),'Fit not converging! ',font=font2,fill=(255, 0, 0, 255))
                
            for uu in range(len(value_var)):
                draw.text((90, 100+uu*20),str(name_var[uu].decode("utf-8")[-15:]) + ' = ' ,font=font2,fill=(0, 0, 0, 255))
                draw.text((200, 100+uu*20),str(math.trunc(value_var[uu]*1000)/1000) + ' (' + str(math.trunc(errneg_var[uu]*10000)/10000) + ',' + str(math.trunc(errpos_var[uu]*10000)/10000) + ')' ,font=font2,fill=(0, 0, 0, 255))
                draw.text((320, 100+uu*20),str(unit_var[uu].decode("utf-8")) ,font=font2,fill=(0, 0, 0, 255))

        else:
            numIndex=int(frameNum-(frame_numtot-frame_numtot_external))
            print(numIndex)

            name_var,value_var,errneg_var,errpos_var,unit_var = read_spectral_fit_info(0,directory_output,'TSMap_'+modeltoplot)
            draw.text((100, 80),'External trigger',font=font3,fill=(255, 0, 0, 255))# TRUE????????????????????? Existing?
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
        
    # read png for CNN
    name_varCNN,value_varCNN,errneg_varCNN,errpos_varCNN,unit_varCNN = read_spectral_fit_info(0,directory_output,'CNN_'+modeltoplot)

    for f in os.listdir(directory_output):
        if f.lower().endswith(".png") and "raw_spectrum_CNN_"+str(modeltoplot) in f:

            num = re.findall(r"\d+", directory_output+ f)[-1]
            print('+++++++++++++++++++++++++++++++++++++++++++++ ',num)
            img = Image.open(directory_output+ f)
            txt = Image.new("RGBA", img.size)
            font = ImageFont.truetype("DejaVuSans.ttf", 10)

            font3 = ImageFont.truetype("DejaVuSans.ttf", 20)
            draw = ImageDraw.Draw(txt)
            draw.text((500, 30),'CNN trigger' ,font=font3,fill=(255, 0, 0, 255))
            draw.text((500, 70),str(modeltoplot) ,font=font3,fill=(255, 0, 0, 255))
            draw.text((500, 100),'Trigger at '+str(num)+' s',font=font,fill=(0, 0, 0, 255))
            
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


def create_output_files_transient(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
    import sys
    import os
    import re
    import json
    from astropy.time import Time
    from astropy.coordinates import SkyCoord
    import astropy.units as u

    sys.path.append(lib_dir)
    from funzioni_comuni import read_cosi_ts_detect,read_base_pipeline_params,read_trigger_content_multiple_yaml,select_data_transient,read_cosi_AD_detect,read_cosi_CNN_detect
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    threshold_TS=full_config["general_pipeline_config"]["ts_threshold"]
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]

    full_config2 = Configurator.open(anomaly_config)
    threshold_loss = full_config2["loss_threshold"]

    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)
    ## Anomaly detection trigger
    AD_tstart,AD_tmax,AD_tstop,AD_maximumloss=read_cosi_AD_detect(directory_output+'output_anomaly.txt')
    CNN_measured_l,CNN_measured_b,CNN_maxumumCTS,CNN_tmax=read_cosi_CNN_detect(directory_output+'output_cnn.txt')
   
    nameFiles_TS = []
    trigger_TS = []
    trigger_l = []
    trigger_b = []

    for f in os.listdir(directory_output+'timescan/'):
        if f.lower().endswith(".txt"):
            fileName=directory_output+'timescan/'+ f
            nameFiles_TS.append(fileName)
            print(f)

    nameFiles_TS_sorted = sorted(
        nameFiles_TS,
        key=lambda f: int(re.findall(r'\d+', f)[-1])
    )

    triggertype="NONE"
    first_time=1e20
    first_latitude=0
    first_longitude=0

    id_transient=0
    
    ## External trigger
    for i in range(len(externalTrigger_start)):
        time_start=str(int(externalTrigger_start[i]))
        time_stop=str(int(externalTrigger_stop[i]))
        
        measured_l,measured_b,error_coo,maxumumTS=read_cosi_ts_detect(directory_output+'cosi-tsdetect_'+time_start+'.txt')
        if maxumumTS>float(threshold_TS):
            select_data_transient(cosipy_yaml_input,lib_dir,time_start,time_stop,'/home/gamma/workspace/data/',0,0,id_transient,time_tot_start,time_tot_stop)
            id_transient+=1

    # Blind searches ###############
    # TSMap
    time_frame=0
    for file in nameFiles_TS_sorted:
        measured_l_tmp,measured_b_tmp,error_coo_tmp,maxumumTS_tmp=read_cosi_ts_detect(file)
        timestart=t_scan_start_source + (time_frame*t_scan_delta)
        timestop= timestart + t_scan_delta
        if maxumumTS_tmp>float(threshold_TS):
            select_data_transient(cosipy_yaml_input,lib_dir,timestart,timestop,'/home/gamma/workspace/data/',1,0,id_transient,time_tot_start,time_tot_stop)
            id_transient+=1
        time_frame+=1

    # Anomaly detection + CNN output
    if AD_maximumloss>float(threshold_loss):
        select_data_transient(cosipy_yaml_input,lib_dir,AD_tstart,AD_tstop,'/home/gamma/workspace/data/',0,1,id_transient,time_tot_start,time_tot_stop)
        id_transient+=1
        
def prepare_alert_external(cosipy_yaml_input,lib_dir):
    import sys
    import os
    import re
    import json
    from astropy.time import Time
    from astropy.coordinates import SkyCoord
    import astropy.units as u

    sys.path.append(lib_dir)
    from funzioni_comuni import read_cosi_ts_detect,read_base_pipeline_params,read_trigger_content_multiple_yaml,read_cosi_AD_detect,read_cosi_CNN_detect
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    threshold_TS=full_config["general_pipeline_config"]["ts_threshold"]
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]
    full_config2 = Configurator.open(anomaly_config)
    threshold_loss = full_config2["loss_threshold"]

    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)
    
    nameFiles_TS = []
    trigger_TS = []
    trigger_l = []
    trigger_b = []

    for f in os.listdir(directory_output+'timescan/'):
        if f.lower().endswith(".txt"):
            fileName=directory_output+'timescan/'+ f
            nameFiles_TS.append(fileName)
            print(f)

    nameFiles_TS_sorted = sorted(
        nameFiles_TS,
        key=lambda f: int(re.findall(r'\d+', f)[-1])
    )
    
    ## Anomaly detection trigger
    AD_tstart,AD_tmax,AD_tstop,AD_maximumloss=read_cosi_AD_detect(directory_output+'output_anomaly.txt')
    CNN_measured_l,CNN_measured_b,CNN_maxumumCTS,CNN_tmax=read_cosi_CNN_detect(directory_output+'output_cnn.txt')
   
    triggertype="NONE"
    first_time=1e20
    first_latitude=0
    first_longitude=0

    with open(directory_output+"Pseudo_alert.txt", "w") as f:
        print('Alert from external trigger ',file=f)
        print('Origin XYZ (Fast pipeline, GCN...)',file=f)

        for i in range(len(externalTrigger_start)):
            time_start=str(int(externalTrigger_start[i]))
            time_stop=str(int(externalTrigger_stop[i]))
            
            measured_l,measured_b,error_coo,maxumumTS=read_cosi_ts_detect(directory_output+'cosi-tsdetect_'+time_start+'.txt')
            if maxumumTS>float(threshold_TS):
                triggertype="EXTERNAL"
                if first_time>int(time_start):
                    first_time=int(time_start)
                    first_latitude=measured_l
                    first_longitude=measured_b
                    
                print('Confirmed_ext ',1,file=f)
                print('timeStart ',time_start,file=f)
                print('timeStart ',time_stop,file=f)
                print('Galactic_long ', measured_l,file=f)
                print('Galactic_lat ',measured_b,file=f)
                print('Resolution ',error_coo,file=f)
                print('Max_TS= ',maxumumTS,file=f)
            else:
                print('Confirmed_ext ',0,file=f)
                print('timeStart ',time_start,file=f)
                print('timeStart ',time_stop,file=f)

        print('',file=f)
        print('#############################',file=f)
        print('Alert from TSmap scan ',file=f)
        time_frame=0
        number_trigger_frames=0
        for file in nameFiles_TS_sorted:
            measured_l_tmp,measured_b_tmp,error_coo_tmp,maxumumTS_tmp=read_cosi_ts_detect(file)
            timestart=t_scan_start_source + (time_frame*t_scan_delta)
            timestop= timestart + t_scan_delta
            if maxumumTS_tmp>float(threshold_TS):
                if triggertype=="EXTERNAL" or triggertype=="SCAN+EXTERNAL":
                    triggertype="SCAN+EXTERNAL"
                else:
                    triggertype="SCAN"

                if first_time>int(timestart):
                    first_time=int(timestart)
                    first_latitude=measured_l
                    first_longitude=measured_b

                print('Independent ',1,file=f)
                print('timeStart ',timestart,file=f)
                print('timeStart ',timestop,file=f)
                print('Galactic_long ', measured_l_tmp,file=f)
                print('Galactic_lat ',measured_b_tmp,file=f)
                print('Resolution ',error_coo_tmp,file=f)
                print('Max_TS= ',maxumumTS_tmp,file=f)
                print('',file=f)
                number_trigger_frames+=1
                
            time_frame+=1
        if number_trigger_frames==0:
            print('Independent ',0,file=f)

        
        print('',file=f)
        print('#############################',file=f)
        print('Alert from Anomaly detection + CNN ',file=f)
        if AD_maximumloss>float(threshold_loss):
            print('timeStart ',AD_tstart,file=f)
            print('timeStop ',AD_tstop,file=f)
            print('Galactic_long ', CNN_measured_l,file=f)
            print('Galactic_lat ',CNN_measured_b,file=f)
            print('MaxLoss ',AD_maximumloss,file=f)
            
    ####################################################################
    # save json ########################################################
    ####################################################################
    t = Time(first_time, format="unix", scale="utc")
    dt = t.to_datetime()
    l =  first_latitude * u.deg
    b =  first_longitude * u.deg

    c = SkyCoord(l=l, b=b, frame="galactic")
    ra  = c.icrs.ra.deg
    dec = c.icrs.dec.deg

    
    data = {
        "$schema": "https://gcn.nasa.gov/schema/XXXXXXXXXXXXXXXXX.json",
        "mission": "COSI",
        "instrument": "GCT",
        "pipeline": "Comprehensive pipeline",
        "messenger": "EM",
        "alert_datetime": str(dt),
        "alert_type": triggertype,
        "event_name": "GRBXYZ",
        "trigger_time": str(dt),
        "ra": ra,
        "dec": dec,
        "ra_dec_error": 0.0,
        "algorithm": "TSMap",
        "trigger_date": str(dt),
    }
            
    with open(directory_output+"XXXXXXX.json", "w") as f:
        json.dump(data, f, indent=2)


    ####################################################################
    # save txt  ########################################################
    ####################################################################
    with open(directory_output+"XXXXXXX.cosi.txt", "w") as f:
        print('//////////////////////////////////////////////////////////////////////',file=f)
        print('TITLE: GCN COSI NOTICE ',file=f)
        print('NOTICE_DATE: '+str(dt),file=f)
        print('NOTICE_TYPE: '+triggertype,file=f)
        print('SOURCE_OBJ: XXXXXX.png',file=f)
        print('REF_NUM: XXXXXX',file=f)
        print('RA: '+str(ra),file=f)
        print('DEC: '+str(dec),file=f)
        print('GAL_COORDS: '+str(first_latitude)+' '+str(first_longitude),file=f)
        print('TRIGGER_DATE: '+str(dt),file=f)


def cleanup_and_format(cosipy_yaml_input,lib_dir):
    # some cleanup and some service directory creation
    
    from PIL import Image,ImageDraw,ImageFont
    import numpy as np
    import cosipy
    from contextlib import redirect_stdout
    import sys
    import subprocess
    sys.path.append(lib_dir)
    from funzioni_comuni import read_base_pipeline_params,read_trigger_content_multiple_yaml,check_start_stop_time
    from threeML import JointLikelihood,DataList,XYLike,Model,PointSource,Constant

    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    directory_output_trigg =full_config["general_pipeline_config"]["directory_output_trigg"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    threshold_TS=full_config["general_pipeline_config"]["ts_threshold"]
    
    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)
    
    # clean up old files
    subprocess.run('mkdir '+directory_output+'timescan', shell=True)

    subprocess.run('mv '+directory_output+'tsel_* '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'bin* '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'*png '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'timescan/*png '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'timescan/*h5 '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'timescan/*txt '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'*pdf '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'results*h5 '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'Pseudo_alert.txt '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'FileOut* '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'file_select_transient*yaml '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'cs*fits '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'timescan/*yaml '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'timescan/*fits '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'Pseudo* '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output+'XXX* '+directory_output+'../../previous/products/', shell=True)
    subprocess.run('mv '+directory_output_trigg+'cs*fits '+directory_output_trigg+'../../previous/products/', shell=True)

    fileName_toClean = directory_output+"cosi-tsdetect_*.txt"
    subprocess.run('mv ' + fileName_toClean + ' '+directory_output+'../../previous/products/',shell=True)
    fileName_toClean = directory_output+"output_anomaly.txt"
    subprocess.run('mv ' + fileName_toClean + ' '+directory_output+'../../previous/products/',shell=True)
    fileName_toClean = directory_output+"output_cnn.txt"
    subprocess.run('mv ' + fileName_toClean + ' '+directory_output+'../../previous/products/',shell=True)
    

def define_day_config(cosipy_yaml_input,lib_dir,dir_mon):
    # reads some standard configuration file, defines a specific format and saves the file
    import yaml
    import io
    from funzioni_comuni import change_yaml_file,extract_date_strings,check_start_stop_time,change_single_level_sub_files
    new_year,new_year_short,new_month,new_day,new_fraction=extract_date_strings(dir_mon)
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    anomaly_config_file = full_config["general_pipeline_config"]["anomaly_config"]
    cnn_config_file =  full_config["general_pipeline_config"]["cnn_config"]

    save_path=""
    save_path2=""
    with open(cosipy_yaml_input) as stream:
        try:
            data_yaml=yaml.safe_load(stream)
            data_yaml2=change_yaml_file(data_yaml,new_year,new_month,new_day,new_fraction)

            save_new_file=dir_mon+new_year+"_"+new_month+"/"+new_year_short+new_month+new_day+"/auxil/"
            new_config_name="pipeline_Comprehensive_GCT_"+new_year_short+new_month+new_day+new_fraction+".yaml"

            data_yaml2['general_pipeline_config']['year']=str(new_year)
            data_yaml2['general_pipeline_config']['month']=str(new_month)
            data_yaml2['general_pipeline_config']['day']=str(new_day)
            data_yaml2['general_pipeline_config']['day_fraction']=str(new_fraction)
            
            save_path=save_new_file+new_config_name
            with open(save_path, "w", encoding="utf-8") as f:
                yaml.dump(data_yaml2, f, sort_keys=False)
                
            save_path2=dir_mon+"../pipeline_Comprehensive_GCT_"+new_year_short+new_month+new_day+new_fraction+".yaml"
            with open(save_path2, "w", encoding="utf-8") as f:
                yaml.dump(data_yaml2, f, sort_keys=False)
                
        except yaml.YAMLError as exc:
            print(exc)

    print('save_path2 for full config ',save_path2)
    # check min and max time of the unbinned input file. Save the info in a tmp file
    start_time,stop_time=check_start_stop_time(lib_dir,save_path2,'/home/gamma/workspace/data/')

    trigger_list2=""
    anomaly_config_file2=""
    cnn_config_file2=""
    full_config2 = Configurator.open(save_path2)
    trigger_list2=full_config2["general_pipeline_config"]["external_trigger_list"]
    anomaly_config_file2 = full_config2["general_pipeline_config"]["anomaly_config"]
    cnn_config_file2 =  full_config2["general_pipeline_config"]["cnn_config"]
    print("NEWFILES CHECK ",trigger_list2,anomaly_config_file2,cnn_config_file2)
    
    # updating external trigger list yaml
    newName_list=change_single_level_sub_files(trigger_list2,dir_mon,new_year,new_month,new_day,new_fraction,new_year_short)
    # updating anomaly yaml
    newName_anomaly=change_single_level_sub_files(anomaly_config_file2,dir_mon,new_year,new_month,new_day,new_fraction,new_year_short)
    # updating cnn yaml
    newName_cnn=change_single_level_sub_files(cnn_config_file2,dir_mon,new_year,new_month,new_day,new_fraction,new_year_short)
        
    # file external file names 
    externalFilesNames=[]
    with open(newName_list, "r") as f:
        dati2 = yaml.safe_load(f)
        for line_file_name in dati2["trigger_files"]:
            externalFilesNames.append(str(line_file_name))

    return save_path2,start_time,stop_time,externalFilesNames,len(externalFilesNames),newName_list,newName_anomaly,newName_cnn

def post_process_f(cosipy_yaml_input,lib_dir,monitor):
    from yayc import Configurator
    import sys
    import subprocess
    sys.path.append(lib_dir)

    full_config = Configurator.open(cosipy_yaml_input)
    unbinned_file_name=full_config["bindata_soubk"]["unbinned_data_file"]
    output_dir=full_config["general_pipeline_config"]["directory_output"]
    move_input_file=full_config["general_pipeline_config"]["move_input_file"]

    unbinned_file_name_new=unbinned_file_name.replace(".fits","_analised.fits")
    if move_input_file==True:
        print('Moving input file ',monitor+"../"+unbinned_file_name,output_dir+"data_grbdc3_full_analyzed.fits")
        subprocess.run('mv '+monitor+'../'+unbinned_file_name+' '+output_dir+"data_grbdc3_full_analyzed.fits", shell=True)
