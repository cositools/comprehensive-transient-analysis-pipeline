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

def execute_threemlfit(cosipy_yaml_input,lib_dir,fitmodel,scanvar,CNNinput,time_tot_start,time_tot_stop):
    import cosipy
    from cosipy.pipeline.task.task import cosi_threemlfit
    import sys
    sys.path.append(lib_dir)
    from common_utilities import read_cosi_ts_detect,read_base_pipeline_params,format_override_val,read_trigger_content_multiple_yaml,read_cosi_CNN_detect,read_cosi_AD_detect,list_and_sort_files
    from PIL import Image, ImageDraw, ImageFont
    from threeML import JointLikelihood,DataList,XYLike,Model,PointSource,Constant
    import numpy as np
    import torch

    print(time_tot_start,time_tot_stop)

    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    threshold_TS=full_config["general_pipeline_config"]["ts_threshold"]
    t_range_type=full_config["general_pipeline_config"]["t_range_type"]
    
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]
    full_config2 = Configurator.open(anomaly_config)
    out_file_AD = full_config2["file_out"]

    cnn_config =full_config["general_pipeline_config"]["cnn_config"]
    full_config3 = Configurator.open(cnn_config)
    out_file_cnn = full_config3["file_out"]

    
    if t_range_type=="full":
        t_scan_start_source=time_tot_start
        t_scan_stop_source=time_tot_stop
        print('Using data full range ',t_scan_start_source,t_scan_stop_source)
    
    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)
    
    array_range_start = torch.zeros(0,dtype=torch.int64)
    array_range_stop = torch.zeros(0,dtype=torch.int64)
    
    if CNNinput==1:
        if scanvar==1:
            fileList_AD = list_and_sort_files(directory_output,out_file_AD+'_scan_','.txt')
            fileList_cnn = list_and_sort_files(directory_output+'timescan/','output_cnn_','.txt')
            for nome_ad, nome_cnn in zip(fileList_AD,fileList_cnn):
                measured_CNN_l,measured_CNN_b,maxumumCTS_CNN,tmax_CNN=read_cosi_CNN_detect(nome_cnn)
                t_loss_start,t_loss_max,t_loss_stop,loss_max=read_cosi_AD_detect(nome_ad)
                var_override1,var_override2,var_override3,var_override4,var_override5,var_override6,var_override7,var_override8,modelname = format_override_val(fitmodel,measured_CNN_l,measured_CNN_b,10.)
                
                img = Image.new("RGBA",size=(1000,1000),color=(255,255,255,255))
                txt = Image.new("RGBA",size=(1000,1000),)
                font = ImageFont.truetype("DejaVuSans.ttf", 40)
                draw = ImageDraw.Draw(txt)
                
                args=['--config',cosipy_yaml_input, '--config_group', 'threemlfit_'+modelname,'--override',var_override1,var_override2,var_override3,var_override4,var_override5,var_override6,var_override7,var_override8,'--overwrite', '--suffix','CNN_'+modelname+'_'+str(t_loss_start),'--output-dir',directory_output+'timescan/','--tstart',str(t_loss_start),'--tstop',str(t_loss_stop)]
            
                # first fill with crash message...
                draw.text((100, 400),"SPECTRAL FIT CRASHED!" ,font=font,fill=(0, 0, 0, 255))
                draw.text((100, 500),"Time "+str(t_loss_start)+' s; model= '+str(modelname)+' CNN',font=font,fill=(0, 0, 0, 255))
                out = Image.alpha_composite(img, txt)
                out.save(str(directory_output)+"timescan/"+"raw_spectrum_CNN_"+str(modelname)+"_"+str(t_loss_start)+".png")
            
                # then in case overwrite...
                print("READY cosi_threemlfit "+modelname)
                cosi_threemlfit(argv=args)
        else:
            for n_t in range(externalTrigger_start.size(0)):
                t_init=externalTrigger_start[n_t]
                t_stop=externalTrigger_stop[n_t]
                array_range_start=torch.cat([array_range_start,torch.tensor([t_init])])
                array_range_stop=torch.cat([array_range_stop,torch.tensor([t_stop])])
                
                measured_CNN_l,measured_CNN_b,maxumumCTS_CNN,tmax_CNN=read_cosi_CNN_detect(directory_output+'output_cnn_ext_'+str(n_t)+'.txt')
                t_loss_start,t_loss_max,t_loss_stop,loss_max=read_cosi_AD_detect(directory_output+out_file_AD+'_ext_'+str(n_t)+'.txt')
                var_override1,var_override2,var_override3,var_override4,var_override5,var_override6,var_override7,var_override8,modelname = format_override_val(fitmodel,measured_CNN_l,measured_CNN_b,10.)

                img = Image.new("RGBA",size=(1000,1000),color=(255,255,255,255))
                txt = Image.new("RGBA",size=(1000,1000),)
                font = ImageFont.truetype("DejaVuSans.ttf", 40)
                draw = ImageDraw.Draw(txt)

                args=['--config',cosipy_yaml_input, '--config_group', 'threemlfit_'+modelname,'--override',var_override1,var_override2,var_override3,var_override4,var_override5,var_override6,var_override7,var_override8,'--overwrite', '--suffix','CNN_'+modelname+'_ext_'+str(n_t),'--output-dir',directory_output,'--tstart',str(t_loss_start),'--tstop',str(t_loss_stop)]
                # first fill with crash message...
                draw.text((100, 400),"SPECTRAL FIT CRASHED!" ,font=font,fill=(0, 0, 0, 255))
                draw.text((100, 500),"Time "+str(t_loss_start)+' s; model= '+str(modelname)+' CNN ext ',font=font,fill=(0, 0, 0, 255))
                out = Image.alpha_composite(img, txt)
                out.save(str(directory_output)+"raw_spectrum_CNN_"+str(modelname)+"_ext_"+str(n_t)+".png")
        
                # then in case overwrite...
                print("READY cosi_threemlfit "+modelname)
                cosi_threemlfit(argv=args)
                
    else:
        if scanvar==1:
            directory_output+="timescan/"
            for time in range(t_scan_start_source,t_scan_stop_source-t_scan_delta,t_scan_delta):
                array_range_start = torch.cat([array_range_start,torch.tensor([time])])
                time_stop = time + t_scan_delta
                array_range_stop = torch.cat([array_range_stop,torch.tensor([time_stop])])    
        else:
            for n_t in range(externalTrigger_start.size(0)):
                t_init=externalTrigger_start[n_t]
                t_stop=externalTrigger_stop[n_t]
                array_range_start=torch.cat([array_range_start,torch.tensor([t_init])])
                array_range_stop=torch.cat([array_range_stop,torch.tensor([t_stop])])
            
        for n_t in range(array_range_start.shape[0]):
            time      =int(array_range_start[n_t])
            time_stop =int(array_range_stop[n_t])
            print('##################################### ',str(time))
            print('##################################### ',str(time_stop))
            measured_l,measured_b,error_coo,maxumumTS=read_cosi_ts_detect(directory_output+'cosi-tsdetect_'+str(time)+'.txt')
                
            var_override1,var_override2,var_override3,var_override4,var_override5,var_override6,var_override7,var_override8,modelname = format_override_val(fitmodel,measured_l,measured_b,error_coo)

                
            img = Image.new("RGBA",size=(1000,1000),color=(255,255,255,255))
            txt = Image.new("RGBA",size=(1000,1000),)
            font = ImageFont.truetype("DejaVuSans.ttf", 40)
            draw = ImageDraw.Draw(txt)
                
            args=['--config',cosipy_yaml_input, '--config_group', 'threemlfit_'+modelname,'--override',var_override1,var_override2,var_override3,var_override4,var_override5,var_override6,var_override7,var_override8,'--overwrite', '--suffix','TSMap_'+modelname+'_'+str(time),'--output-dir',directory_output,'--tstart',str(time),'--tstop',str(time_stop)]
            if maxumumTS>float(threshold_TS):
                # first fill with crash message...
                draw.text((100, 400),"SPECTRAL FIT CRASHED!" ,font=font,fill=(0, 0, 0, 255))
                draw.text((100, 500),"Time "+str(time)+' s; model= '+str(modelname),font=font,fill=(0, 0, 0, 255))
                out = Image.alpha_composite(img, txt)
                out.save(str(directory_output)+"raw_spectrum_TSMap_"+str(modelname)+"_"+str(time)+".png")

                # then in case overwrite...
                print("READY cosi_threemlfit "+modelname)
                cosi_threemlfit(argv=args)
            else:            
                draw.text((100, 400),"Under threshold!" ,font=font,fill=(0, 0, 0, 255))
                draw.text((100, 500),"Time "+str(time)+' s; model= '+str(modelname),font=font,fill=(0, 0, 0, 255))
                out = Image.alpha_composite(img, txt)
                out.save(str(directory_output)+"raw_spectrum_TSMap_"+str(modelname)+"_"+str(time)+".png")
                ###################
                x = np.array([1.0])
                y = np.array([0.0])
                yerr = np.array([1.0])
                plugin = XYLike("single_point", x, y, yerr)
                plugins = DataList(plugin)
                model = Model(
                    PointSource(
                        "src",
                        0, 0,
                        spectral_shape=Constant()
                    )
                )
                model.src.spectrum.main.value = 0.0
                    
                like = JointLikelihood(model, plugins, verbose=False)
                like.fit()
                results=like.results
                results.write_to(str(directory_output)+"results_TSMap_"+str(modelname)+"_"+str(time)+".h5",as_hdf=True)

