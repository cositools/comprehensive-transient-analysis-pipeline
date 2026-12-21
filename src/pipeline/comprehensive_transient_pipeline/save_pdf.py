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
    from common_utilities import read_cosi_ts_detect,read_base_pipeline_params,read_trigger_content_multiple_yaml,read_anomaly_detection_config,list_and_sort_files
    
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    threshold_TS=full_config["general_pipeline_config"]["ts_threshold"]
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]
    cnn_config =full_config["general_pipeline_config"]["cnn_config"]

    full_config2 = Configurator.open(anomaly_config)
    input_file_name = full_config2["input_file"]
    model_file = full_config2["model_file"]
    resolutionImage = full_config2["resolution_angle"]
    out_file_AD = full_config2["file_out"]
    loss_file_curve_name = full_config2["loss_file_curve_name"]
    loss_file_projected_name = full_config2["loss_file_projected_name"]

    full_config3 = Configurator.open(cnn_config)
    out_file_cnn = full_config3["file_out"]
    out_file_image_cnn = full_config3["out_file_image_cnn"]

    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)
    
    # read max TS on single scan intervals 
    maxumumTS_all = []
    maxumum_l = []
    maxumum_b = []
    nameFiles_TS = []
    timeFiles = []

    nameFiles_TS_sorted=list_and_sort_files(directory_output+'timescan/','cosi-tsdetect','.txt')
    
    for name in nameFiles_TS_sorted:
        num = re.findall(r"\d+", name)[-1]
        measured_l_tmp,measured_b_tmp,error_coo_tmp,maxumumTS_tmp=read_cosi_ts_detect(name)
        maxumumTS_all.append(maxumumTS_tmp)
        timeFiles.append(num)
        maxumum_l.append(measured_l_tmp)
        maxumum_b.append(measured_b_tmp)
    
    pages = []
    pngs_sorted = list_and_sort_files(directory_output+'timescan/','raw_ts','.png')
    pngs_ext_sorted = list_and_sort_files(directory_output,'raw_ts','.png')
    pngs_sorted.extend(pngs_ext_sorted)
    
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
    fileList_AD = list_and_sort_files(directory_output,out_file_AD+'_scan_','.txt')
    num_file=0
    
    # scan CNN trigger
    for nome_ad in fileList_AD:
        startAnomaly=-1
        stopAnomaly=-1
        maxAnomaly=-1
    
        f_anomaly_trigg=open(nome_ad)
        content_anomaly = f_anomaly_trigg.read().splitlines()
        for line_anomaly_tot in content_anomaly:
            line_anomaly=line_anomaly_tot.split()
            if line_anomaly[0]=="t_start,":
                startAnomaly=int(line_anomaly[3])
                maxAnomaly=int(line_anomaly[4])
                stopAnomaly=int(line_anomaly[5])

                font_anomaly = ImageFont.truetype("DejaVuSans.ttf", 20)
                img_anomaly = Image.open(directory_output+loss_file_curve_name+'_scan_'+str(num_file)+'.png')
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
                
        img_anomaly4 = Image.open(directory_output+loss_file_projected_name+'_scan_'+str(num_file)+'.png')
        txt_anomaly4 = Image.new("RGBA", img_anomaly4.size)
        out_anomaly4 = Image.alpha_composite(img_anomaly4, txt_anomaly4)
        draw_anomaly4 = ImageDraw.Draw(txt_anomaly4)
        draw_anomaly4.text((0, 0),'Anomaly detection loss projected',font=font_anomaly,fill=(255, 0, 0, 255))
        draw_anomaly4.text((0, 20),'Scan. Detection '+str(num_file),font=font_anomaly,fill=(255, 0, 0, 255))

        out_anomaly4 = Image.alpha_composite(img_anomaly4, txt_anomaly4)
        out_anomaly4=out_anomaly4.resize(imgsize)
        pages.append(out_anomaly4.convert("RGB"))

        img_anomaly5 = Image.open(directory_output+'timescan/'+out_file_image_cnn+'_'+str(num_file)+'.png')
        txt_anomaly5 = Image.new("RGBA", img_anomaly5.size)
        out_anomaly5 = Image.alpha_composite(img_anomaly5, txt_anomaly5)
        draw_anomaly5 = ImageDraw.Draw(txt_anomaly5)
        draw_anomaly5.text((10, 10),'CNN output; Scan; Detection '+str(num_file),font=font_anomaly,fill=(255, 0, 0, 255))
        out_anomaly5 = Image.alpha_composite(img_anomaly5, txt_anomaly5)
        out_anomaly5=out_anomaly5.resize(imgsize)

        pages.append(out_anomaly5.convert("RGB"))
        num_file+=1

    # external CNN trigger
    font22 = ImageFont.truetype("DejaVuSans.ttf", 13)
    font_anomaly_2 = ImageFont.truetype("DejaVuSans.ttf", 15)
    for t in range(len(externalTrigger_start)):
        img_anomaly_ext = Image.open(directory_output+loss_file_projected_name+'_ext_'+str(int(t))+'.png')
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
        img_anomaly_ext2 = Image.open(directory_output+out_file_image_cnn+'_ext'+str(int(t))+'.png')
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
