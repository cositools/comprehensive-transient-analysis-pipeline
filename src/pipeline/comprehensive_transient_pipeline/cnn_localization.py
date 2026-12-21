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

def cnn_locate(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
    import cosipy
    import torch
    import torch.nn as nn
    import subprocess
    from contextlib import redirect_stdout
    import matplotlib.pyplot as plt
    import numpy as np
    from cosipy.pipeline.task.task import cosi_tsdetect
    from cosipy.pipeline.src.io import load_ori
    import sys
    sys.path.append(lib_dir)
    import healpy as hp
    from common_utilities import read_base_pipeline_params,read_file_histo,read_anomaly_detection_config,read_cosi_AD_detect,list_and_sort_files
    from models import CNN3D
    from astropy.time import Time
    from histpy import Histogram
    from mhealpy import HealpixMap
    import mhealpy
    from scoords import SpacecraftFrame
    from astropy.coordinates import SkyCoord
    import astropy.units as u

    print(time_tot_start,time_tot_stop)

    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    threshold_TS=full_config["general_pipeline_config"]["ts_threshold"]
    cnn_config =full_config["general_pipeline_config"]["cnn_config"]
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]
    ori_file2 = full_config["general_pipeline_config"]["ori_file"]
    t_range_type=full_config["general_pipeline_config"]["t_range_type"]
    true_b =  full_config["general_pipeline_config"]["true_position_b"]
    true_l =  full_config["general_pipeline_config"]["true_position_l"]
    show_true_position = full_config["general_pipeline_config"]["show_true_position"]

    binning_time =  full_config["bindata_soubk"]["dt"]

    if t_range_type=="full":
        t_scan_start_source=time_tot_start
        t_scan_stop_source=time_tot_stop
        print('Using data full range ',t_scan_start_source,t_scan_stop_source)

    full_config2 = Configurator.open(anomaly_config)
    out_file_AD = full_config2["file_out"]
        
    full_config3 = Configurator.open(cnn_config)
    input_file_name = full_config3["input_file"]
    model_file = full_config3["model_file"]
    resolutionImage = full_config3["resolution_angle"]
    plotting_window =  full_config3["plotting_window"]
    stepinterval = full_config3["step_interval"]
    out_file_cnn = full_config3["file_out"]
    out_file_image_cnn = full_config3["out_file_image_cnn"]

    fileList_AD = list_and_sort_files(directory_output,out_file_AD+'_scan_','.txt')
    file_num=0
    for name_tmp in fileList_AD:
        t_loss_start,t_loss_max,t_loss_stop,loss_max=read_cosi_AD_detect(name_tmp)
        diffstart=(t_loss_max-t_scan_start_source)/binning_time
    
        numberEventstest=1
        t0_test=0
    
        data_full     = Histogram.open(str(input_file_name))
        binNumTime = int(data_full.project('Time').nbins)
        imagePlotX_Z_t_test = read_file_histo(data_full,t0_test,t0_test+binNumTime,resolutionImage,binNumTime,numberEventstest,binning_time,2)
        start_tmp=int(diffstart)-int(stepinterval)
        if start_tmp<0: start_tmp=0
        stop_tmp=int(diffstart)+int(stepinterval)
        if stop_tmp>=binNumTime: stop_tmp=binNumTime-1
    
        model = CNN3D()
        state = torch.load(lib_dir+model_file)
        model.load_state_dict(state)
    
        lightCurveMax=0
        latMax=0
        longMax=0
        tmax=0
        stepcycle=stepinterval
        widthanalyze=(2*stepcycle)*binning_time
        if stepinterval==0:
            stepcycle=1
            widthanalyze=binning_time

        for t in range(int(stepinterval),int(binNumTime)-int(stepinterval),int(stepcycle)):
            image_for_input = imagePlotX_Z_t_test[0:1,:,:,:,int(t)-int(stepinterval):int(t)+int(stepinterval)+1].sum(dim=4) * (20./float(widthanalyze))
            lightCurveVal=image_for_input[0,0:50,0:100,0:50].sum(dim=2).sum(dim=1).sum(dim=0)
            if lightCurveVal>lightCurveMax:
                lightCurveMax=lightCurveVal
                tmax=t
        print('########################## ',tmax,diffstart)
        lightCurveMax-=widthanalyze*25
        rescalingFactor=lightCurveMax/1000. # Temporary solution for the extremely bright events. The training is done on events with integral of the order of 1000 CTS
    
        image_for_input = imagePlotX_Z_t_test[0:1,:,:,:,int(start_tmp):int(stop_tmp)+1].sum(dim=4) * (20./float(widthanalyze)) / rescalingFactor
        outTEST=model(image_for_input)
        latMax=np.rad2deg(outTEST[0,0].detach().numpy())
        longMax_cos=outTEST[0,1].detach().numpy()
        longMax_sin=outTEST[0,2].detach().numpy()
        longMax=np.rad2deg(np.atan2(longMax_sin,longMax_cos))
        
        if longMax<0:
            longMax+=360
    
        skymaptoplot = imagePlotX_Z_t_test[0,:,:,0:10,int(start_tmp):int(stop_tmp)+1].sum(dim=3).sum(dim=2)

        #####################################
        ori = load_ori(str(ori_file2))
        tmiddle=t_scan_start_source+(diffstart+0.5)*binning_time
        attitude = ori.interp_attitude(Time(tmiddle, format='unix') )
        m = HealpixMap(nside = 8, coordsys=SpacecraftFrame( attitude = attitude))
        #####################################

        ellypseOr = np.deg2rad(0)
        
        # punti dell'ellisse
        ang = np.linspace(0, 2*np.pi, 400)
        xang = 10 * np.cos(ang)
        yang = 10 * np.sin(ang)
        
        # rotazione
        xr_ang = xang*np.cos(ellypseOr) - yang*np.sin(ellypseOr)
        yr_ang = xang*np.sin(ellypseOr) + yang*np.cos(ellypseOr)
        arrTest_2 = np.zeros(data_full.project('PsiChi').nbins)
        for i in range(skymaptoplot.shape[0]):
            for ii in range(skymaptoplot.shape[1]):
                ang1=np.deg2rad(float(i*(180. / resolutionImage))+1e-4)
                ang2=np.deg2rad(float(ii*(360. / (2 * resolutionImage)))+1e-4)
                m[m.ang2pix(ang1, ang2)]+=skymaptoplot[i][ii]
    
        print("latMax,longMax ",latMax,longMax)

        fig,ax = plt.subplots(subplot_kw = {'projection':'mollview', 'coord':'G'})
        m.plot(ax=ax,vmin=0)
    
        c = SkyCoord(lon = longMax*u.deg, lat = (90 - latMax)*u.deg, frame = SpacecraftFrame(attitude = attitude) )
        coordin_new=c.transform_to('galactic')
        ax.scatter(coordin_new.l.value*u.deg,coordin_new.b.value*u.deg, marker='o', color='red', s=10, zorder=5 ,transform=ax.get_transform('world'))
    
        lon_ell = float(coordin_new.l.value) + xr_ang
        lat_ell = float(coordin_new.b.value) + yr_ang
        if show_true_position==True:
            ax.scatter(true_l,true_b, marker='*',  color='red', s=50, zorder=5, transform=ax.get_transform('world'))

        ax.scatter(
            lon_ell*u.deg,
            lat_ell*u.deg,
            color='red',
            marker='o',
            s=0.05,
            transform=ax.get_transform('world'),
            zorder=4
        )
        plt.savefig(directory_output+'timescan/'+out_file_image_cnn+'_'+str(file_num)+'.png')

        out_file_tmp = out_file_cnn+"_"+str(file_num)+".txt"
        file_CNN_save = open(directory_output+'timescan/'+out_file_tmp,'w')
        print('l= ',coordin_new.l.value*u.deg,' b= ',coordin_new.b.value*u.deg,file=file_CNN_save)
        print('tmax= ',int(t_scan_start_source)+int(diffstart),' max= ', float(lightCurveMax),file=file_CNN_save)
        file_CNN_save.close()
        file_num+=1

def cnn_locate_ext(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
    import cosipy
    import torch
    import torch.nn as nn
    import subprocess
    from contextlib import redirect_stdout
    import matplotlib.pyplot as plt
    import numpy as np
    from cosipy.pipeline.task.task import cosi_tsdetect
    from cosipy.pipeline.src.io import load_ori
    import sys
    sys.path.append(lib_dir)
    import healpy as hp
    from common_utilities import read_base_pipeline_params,read_file_histo,read_anomaly_detection_config,read_cosi_AD_detect,read_trigger_content_multiple_yaml
    from models import CNN3D
    from astropy.time import Time
    from histpy import Histogram
    from mhealpy import HealpixMap
    import mhealpy
    from scoords import SpacecraftFrame
    from astropy.coordinates import SkyCoord
    import astropy.units as u

    print(time_tot_start,time_tot_stop)

    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    threshold_TS=full_config["general_pipeline_config"]["ts_threshold"]
    cnn_config =full_config["general_pipeline_config"]["cnn_config"]
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]
    ori_file2 = full_config["general_pipeline_config"]["ori_file"]
    t_range_type=full_config["general_pipeline_config"]["t_range_type"]
    true_b =  full_config["general_pipeline_config"]["true_position_b"]
    true_l =  full_config["general_pipeline_config"]["true_position_l"]
    show_true_position = full_config["general_pipeline_config"]["show_true_position"]

    binning_time =  full_config["bindata_soubk"]["dt"]

    if t_range_type=="full":
        t_scan_start_source=time_tot_start
        t_scan_stop_source=time_tot_stop
        print('Using data full range ',t_scan_start_source,t_scan_stop_source)

    full_config2 = Configurator.open(anomaly_config)
    out_file_AD = full_config2["file_out"]

    full_config3 = Configurator.open(cnn_config)
    input_file_name = full_config3["input_file"]
    model_file = full_config3["model_file"]
    resolutionImage = full_config3["resolution_angle"]
    plotting_window =  full_config3["plotting_window"]
    stepinterval = full_config3["step_interval"]
    out_file_cnn = full_config3["file_out"]
    out_file_image_cnn = full_config3["out_file_image_cnn"]

    model = CNN3D()
    state = torch.load(lib_dir+model_file)
    model.load_state_dict(state)

    numberEventstest=1
    t0_test=0

    data_full     = Histogram.open(str(input_file_name))
    binNumTime = int(data_full.project('Time').nbins)
    
    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)
    for n_t in range(externalTrigger_start.size(0)):

        t_init=externalTrigger_start[n_t]
        t_stop=externalTrigger_stop[n_t]
        bin_start=int(t_init-t_scan_start_source)
        bin_stop=int(t_stop-t_scan_start_source)
        if bin_start<0:
            bin_start=0
        if bin_stop<0:
            bin_stop=0
        
        if bin_start>=binNumTime:
            bin_start=binNumTime-1
        if bin_stop>=binNumTime:
            bin_stop=binNumTime-1
            
        binNumTime_new=bin_stop-bin_start

        print('bin_start,bin_stop= ',bin_start,bin_stop)
        imagePlotX_Z_t_test = read_file_histo(data_full,bin_start,bin_stop,resolutionImage,binNumTime_new,numberEventstest,binning_time,2)
        print('imagePlotX_Z_t_test ',imagePlotX_Z_t_test.size(4))

        lightCurveMax=0
        latMax=0
        longMax=0
        tmax=0
    
        stepcycle=stepinterval
        widthanalyze=(2*stepcycle)*binning_time
        if stepinterval==0:
            stepcycle=1
            widthanalyze=binning_time
        
        for t in range(int(stepinterval),binNumTime_new-int(stepinterval),int(stepcycle)):
            image_for_input = imagePlotX_Z_t_test[0:1,:,:,:,int(t)-int(stepinterval):int(t)+int(stepinterval)+1].sum(dim=4) * (20./float(widthanalyze))
            lightCurveVal=image_for_input[0,0:50,0:100,0:50].sum(dim=2).sum(dim=1).sum(dim=0)
            if lightCurveVal>lightCurveMax:
                lightCurveMax=lightCurveVal
                tmax=t
        
        out_tmp=directory_output+out_file_AD+"_ext_"+str(n_t)+".txt"
        t_loss_start,t_loss_max,t_loss_stop,loss_max=read_cosi_AD_detect(out_tmp)
        diffstart=(t_loss_max-t_init)/binning_time
        if diffstart<0: diffstart=0
        if diffstart>=binNumTime_new: diffstart=binNumTime_new-1
        
        start_tmp=int(diffstart)-int(stepinterval)
        if start_tmp<0: start_tmp=0
        stop_tmp=int(diffstart)+int(stepinterval)
        if stop_tmp>=binNumTime_new: stop_tmp=binNumTime_new-1

        print('########################## ',diffstart)
        lightCurveMax-=widthanalyze*25
        rescalingFactor=lightCurveMax/1000. # Temporary solution for the extremely bright events. The training is done on events with integral of the order of 1000 CTS
        image_for_input = imagePlotX_Z_t_test[0:1,:,:,:,start_tmp:stop_tmp+1].sum(dim=4) * (20./float(widthanalyze)) / rescalingFactor
        outTEST=model(image_for_input)
        latMax=np.rad2deg(outTEST[0,0].detach().numpy())
        longMax_cos=outTEST[0,1].detach().numpy()
        longMax_sin=outTEST[0,2].detach().numpy()
        longMax=np.rad2deg(np.atan2(longMax_sin,longMax_cos))
            
        if longMax<0:
            longMax+=360

        print('start_tmp,stop_tmp= ',start_tmp,stop_tmp)
        skymaptoplot = imagePlotX_Z_t_test[0,:,:,0:10,start_tmp:stop_tmp+1].sum(dim=3).sum(dim=2)
    
        #####################################
        ori = load_ori(str(ori_file2))
        tmiddle=t_init+(diffstart+0.5)*binning_time
        attitude = ori.interp_attitude(Time(tmiddle, format='unix') )
        m = HealpixMap(nside = 8, coordsys=SpacecraftFrame( attitude = attitude))
        #####################################
        ellypseOr = np.deg2rad(0)
        # punti dell'ellisse
        ang = np.linspace(0, 2*np.pi, 400)
        xang = 10 * np.cos(ang)
        yang = 10 * np.sin(ang)

        # rotazione
        xr_ang = xang*np.cos(ellypseOr) - yang*np.sin(ellypseOr)
        yr_ang = xang*np.sin(ellypseOr) + yang*np.cos(ellypseOr)

        for i in range(skymaptoplot.shape[0]):
            for ii in range(skymaptoplot.shape[1]):
                ang1=np.deg2rad(float(i*(180. / resolutionImage))+1e-4)
                ang2=np.deg2rad(float(ii*(360. / (2 * resolutionImage)))+1e-4)
                m[m.ang2pix(ang1, ang2)]+=skymaptoplot[i][ii]
    
        print("latMax,longMax ",latMax,longMax)

        fig,ax = plt.subplots(subplot_kw = {'projection':'mollview', 'coord':'G'})
        m.plot(ax=ax,vmin=0)
        c = SkyCoord(lon = longMax*u.deg, lat = (90 - latMax)*u.deg, frame = SpacecraftFrame(attitude = attitude) )
        coordin_new=c.transform_to('galactic')
        ax.scatter(coordin_new.l.value*u.deg,coordin_new.b.value*u.deg, marker='o', color='red', s=10, zorder=5 ,transform=ax.get_transform('world'))

        lon_ell = float(coordin_new.l.value) + xr_ang
        lat_ell = float(coordin_new.b.value) + yr_ang

        if show_true_position==True:
            ax.scatter(true_l,true_b, marker='*',  color='red', s=50, zorder=5, transform=ax.get_transform('world'))

        ax.scatter(
            lon_ell*u.deg,
            lat_ell*u.deg,
            color='red',
            marker='o',
            s=0.05,
            transform=ax.get_transform('world'),
            zorder=4
        )
    
        plt.savefig(directory_output+out_file_image_cnn+'_ext'+str(n_t)+'.png')

        file_CNN_save = open(directory_output+out_file_cnn+"_ext_"+str(n_t)+".txt",'w')
        print('l= ',coordin_new.l.value*u.deg,' b= ',coordin_new.b.value*u.deg,file=file_CNN_save)
        print('tmax= ',int(t_init)+int(diffstart),' max= ', float(lightCurveMax),file=file_CNN_save)
        file_CNN_save.close()
