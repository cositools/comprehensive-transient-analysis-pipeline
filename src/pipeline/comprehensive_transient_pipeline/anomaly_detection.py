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

def anomaly_detection_autoencoder(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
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
    from common_utilities import read_base_pipeline_params,read_file_histo,read_anomaly_detection_config
    from models import Autoencoder
    from astropy.time import Time
    from histpy import Histogram
    from mhealpy import HealpixMap
    from scoords import SpacecraftFrame
    
    print(time_tot_start,time_tot_stop)
    
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]
    ori_file2 = full_config["general_pipeline_config"]["ori_file"]
    t_range_type=full_config["general_pipeline_config"]["t_range_type"]
    show_true_position = full_config["general_pipeline_config"]["show_true_position"]
    true_b =  full_config["general_pipeline_config"]["true_position_b"]
    true_l =  full_config["general_pipeline_config"]["true_position_l"]

    binning_time =  full_config["bindata_soubk"]["dt"]
    
    if t_range_type=="full":
        t_scan_start_source=time_tot_start
        t_scan_stop_source=time_tot_stop
        print('Using data full range ',t_scan_start_source,t_scan_stop_source)
        
    criterion = nn.CrossEntropyLoss()

    full_config2 = Configurator.open(anomaly_config)
    input_file_name = full_config2["input_file"]
    model_file = full_config2["model_file"]
    resolutionImage = full_config2["resolution_angle"]
    plotting_window =  full_config2["plotting_window"]
    threshold_loss = full_config2["loss_threshold"]
    out_file = full_config2["file_out"]
    
    loss_file_curve_name = full_config2["loss_file_curve_name"]
    loss_file_2d_name = full_config2["loss_file_2d_name"]
    loss_file_projected_name = full_config2["loss_file_projected_name"]
    
    numberEventstest=1
    t0_test=0
    
    data_full     = Histogram.open(str(input_file_name))
    binNumTime = int(data_full.project('Time').nbins)

    print('READFILE')
    imagePlotX_Z_t_test = read_file_histo(data_full,t0_test,t0_test+binNumTime,resolutionImage,binNumTime,numberEventstest,binning_time,1)
    print('READFILE DONE')

    model = Autoencoder()
    state = torch.load(lib_dir+str(model_file))
    model.load_state_dict(state)

    lossTensor = torch.zeros(int(binNumTime))
    frameNum = torch.zeros(int(binNumTime))
    
    lossMap_3D_tmp = torch.zeros((numberEventstest,resolutionImage,resolutionImage,resolutionImage,int(binNumTime)))
    signalMap_3D_tmp = torch.zeros((numberEventstest,resolutionImage,resolutionImage,resolutionImage,int(binNumTime)))
    modelMap_3D_tmp = torch.zeros((numberEventstest,resolutionImage,resolutionImage,resolutionImage,int(binNumTime)))

    max_loss=-1
    max_loss_time=-1
    time_detection_first=-1
    time_detection_last=-1
    detection_first_tensor=torch.empty(0)
    detection_last_tensor=torch.empty(0)
    detection_max_tensor=torch.empty(0)
    detection_max_loss_tensor=torch.empty(0)
    
    print(binNumTime,' time bins')
    for t in range(0,binNumTime):
        image_for_input = imagePlotX_Z_t_test[:,:,:,:,int(t)]*(1./float(binning_time))
        outTEST=model(image_for_input)
        lossPlot = criterion(outTEST,image_for_input)
        frameNum[int(t)]=int(t)
        lossTensor[int(t)]=float(lossPlot)
        outClone=outTEST.detach()
        imageClone=image_for_input.detach()
        lossMap_3D_tmp[0:1,:,:,:,int(t)] += (outClone - imageClone)**2
        signalMap_3D_tmp[0:1,:,:,:,int(t)] += imageClone
        modelMap_3D_tmp[0:1,:,:,:,int(t)] += outClone

        if lossPlot>threshold_loss:
            if time_detection_first==-1:
                time_detection_first=t
                detection_first_tensor=torch.cat([detection_first_tensor,torch.tensor([time_detection_first])])
            else:
                if lossPlot>max_loss:
                    max_loss=lossPlot
                    max_loss_time = int(t)
        else:
            if time_detection_first!=-1:
                time_detection_last=t
                detection_last_tensor=torch.cat([detection_last_tensor,torch.tensor([time_detection_last])])
                detection_max_tensor=torch.cat([detection_max_tensor,torch.tensor([max_loss_time])])
                detection_max_loss_tensor=torch.cat([detection_max_loss_tensor,torch.tensor([max_loss])])
                
            time_detection_first=-1
            time_detection_last=-1
            max_loss=-1
            max_loss_time=-1
            
        print('done time ',t)

    for n_det in range(detection_last_tensor.shape[0]):
        name_file_tmp = (directory_output+out_file)+"_scan_"+str(n_det)+".txt"
    
        # save the timing of the transient
        fout_trigg= open(name_file_tmp,'w')
        if detection_first_tensor[n_det]>=0:
            transientstart=int(t_scan_start_source)+int(detection_first_tensor[n_det])*binning_time
            transientstop=int(t_scan_start_source)+int(detection_last_tensor[n_det])*binning_time
            maximum_time=int(t_scan_start_source)+int(detection_max_tensor[n_det])*binning_time
            print('t_start, t_max, t_stop ',transientstart,maximum_time,transientstop,file=fout_trigg)
            print('max_loss ',float(detection_max_loss_tensor[n_det]),file=fout_trigg)
        fout_trigg.close()

        first_time=detection_first_tensor[n_det]
        last_time=detection_last_tensor[n_det]
        max_time=detection_max_tensor[n_det]

        print('NumBinsTime ######################################### ',first_time,max_time,last_time)
        
        skymaptoplot = torch.t(lossMap_3D_tmp[0,:,:,0:10,int(max_time-plotting_window):int(max_time+plotting_window)].sum(dim=3).sum(dim=2))
        ori = load_ori(str(ori_file2))
        tmiddle=t_scan_start_source+max_time*binning_time
        m = HealpixMap(nside = 8, coordsys=SpacecraftFrame( attitude = ori.interp_attitude(Time(tmiddle, format='unix')   )))

        for i in range(skymaptoplot.shape[0]):
            for ii in range(skymaptoplot.shape[1]):
                ang1=np.deg2rad(float(ii*(180. / resolutionImage))+1e-4)
                ang2=np.deg2rad(float(i*(360. / resolutionImage))+1e-4)
                m[m.ang2pix(ang1, ang2)]+=skymaptoplot[i][ii]

        plt.figure(figsize=(16.03, 10.41) ) 
        plt.plot(frameNum,lossTensor)
        plt.vlines(x=first_time,ymin=0,ymax=0.1,colors='red',label='start transient '+str(n_det))
        plt.vlines(x=last_time,ymin=0,ymax=0.1,colors='red',label='stop transient '+str(n_det))
        plt.title('Anomaly detection - Loss curve')
        plt.xlabel("Frame number")
        plt.ylabel('Loss curve')
        plt.savefig(directory_output+loss_file_curve_name+'_scan_'+str(n_det)+'.png')
    
        plt.figure(figsize=(16.03, 10.41) ) 
        plt.imshow(skymaptoplot.detach().numpy())
        plt.gca().invert_yaxis() 
        plt.title('LossMap - example; Test set')
        plt.xlabel('Bin X')
        plt.ylabel('Bin Y')
        plt.colorbar()
        plt.savefig(directory_output+loss_file_2d_name+'_scan_'+str(n_det)+'.png')

        fig,ax = plt.subplots(subplot_kw = {'projection':'mollview', 'coord':'G'})
        m.plot(ax=ax,vmin=0)
        if show_true_position==True:
            ax.scatter(true_l, true_b, marker='*', color='red', s=50, zorder=5, transform=ax.get_transform('world'))
    
        plt.savefig(directory_output+loss_file_projected_name+'_scan_'+str(n_det)+'.png')

def anomaly_detection_autoencoder_ext(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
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
    from common_utilities import read_base_pipeline_params,read_file_histo,read_anomaly_detection_config,read_trigger_content_multiple_yaml
    from models import Autoencoder
    from astropy.time import Time
    from histpy import Histogram
    from mhealpy import HealpixMap
    from scoords import SpacecraftFrame
    
    print(time_tot_start,time_tot_stop)

    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]
    ori_file2 = full_config["general_pipeline_config"]["ori_file"]
    t_range_type=full_config["general_pipeline_config"]["t_range_type"]
    show_true_position = full_config["general_pipeline_config"]["show_true_position"]
    true_b =  full_config["general_pipeline_config"]["true_position_b"]
    true_l =  full_config["general_pipeline_config"]["true_position_l"]
    binning_time =  full_config["bindata_soubk"]["dt"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]

    if t_range_type=="full":
        t_scan_start_source=time_tot_start
        t_scan_stop_source=time_tot_stop
        print('Using data full range ',t_scan_start_source,t_scan_stop_source)

    full_config2 = Configurator.open(anomaly_config)
    input_file_name = full_config2["input_file"]
    model_file = full_config2["model_file"]
    resolutionImage = full_config2["resolution_angle"]
    plotting_window =  full_config2["plotting_window"]
    threshold_loss = full_config2["loss_threshold"]
    out_file = full_config2["file_out"]

    loss_file_curve_name = full_config2["loss_file_curve_name"]
    loss_file_2d_name = full_config2["loss_file_2d_name"]
    loss_file_projected_name = full_config2["loss_file_projected_name"]
    
    criterion = nn.CrossEntropyLoss()
    
    numberEventstest=1
    t0_test=0
    data_full     = Histogram.open(str(input_file_name))
    binNumTime = int(data_full.project('Time').nbins)
    print('nbins= ',binNumTime,' timeFrame= ',t_scan_start_source,t_scan_stop_source)
    model = Autoencoder()
    state = torch.load(lib_dir+str(model_file))
    model.load_state_dict(state)
    
    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)
    for n_t in range(externalTrigger_start.size(0)):
        max_loss=0
        max_loss_time=-1
        time_detection_first=-1
        time_detection_last=-1
        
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
        
        lossMap_3D_tmp   = torch.zeros((numberEventstest,resolutionImage,resolutionImage,resolutionImage,int(binNumTime_new)))
        signalMap_3D_tmp = torch.zeros((numberEventstest,resolutionImage,resolutionImage,resolutionImage,int(binNumTime_new)))
        modelMap_3D_tmp  = torch.zeros((numberEventstest,resolutionImage,resolutionImage,resolutionImage,int(binNumTime_new)))
        lossTensor = torch.zeros(int(binNumTime_new))
        frameNum = torch.zeros(int(binNumTime_new))

        print('BinStart-Stop ############### ',n_t,bin_start,bin_stop)
        print('READFILE')
        imagePlotX_Z_t_test = read_file_histo(data_full,bin_start,bin_stop,resolutionImage,binNumTime_new,numberEventstest,binning_time,1)
        print('READFILE DONE')
    
        print(binNumTime_new,' time bins;  imagePlotX_Z_t_test= ',imagePlotX_Z_t_test.size(4))

        for t in range(0,binNumTime_new):
            image_for_input = imagePlotX_Z_t_test[:,:,:,:,int(t)]*(1./float(binning_time))
            outTEST=model(image_for_input)
            lossPlot = criterion(outTEST,image_for_input)
            frameNum[int(t)]=int(t)
            lossTensor[int(t)]=float(lossPlot)
            outClone=outTEST.detach()
            imageClone=image_for_input.detach()
            lossMap_3D_tmp[0:1,:,:,:,int(t)] += (outClone - imageClone)**2
            signalMap_3D_tmp[0:1,:,:,:,int(t)] += imageClone
            modelMap_3D_tmp[0:1,:,:,:,int(t)] += outClone
            if lossPlot>threshold_loss:
                time_detection_last=t
                if time_detection_first==-1:
                    time_detection_first=t
            
            if lossPlot>max_loss:
                max_loss=lossPlot
                max_loss_time = int(t)
                print('done time ',t)
        
        # save the timing of the transient
        out_file_ext=out_file+"_ext_"+str(n_t)+".txt"
        fout_trigg= open(directory_output+out_file_ext,'w')
        if time_detection_first>=0:
            transientstart=int(t_init)+time_detection_first*binning_time
            transientstop=int(t_init)+time_detection_last*binning_time
            maximum_time=int(t_init)+max_loss_time*binning_time
            print('t_start, t_max, t_stop ',transientstart,maximum_time,transientstop,file=fout_trigg)
            print('max_loss ',float(max_loss),file=fout_trigg)
        fout_trigg.close()

        print('############################# ',max_loss_time,plotting_window)
        min_range_plot=max_loss_time-plotting_window
        max_range_plot=max_loss_time+plotting_window
        if min_range_plot<0: min_range_plot=0
        if max_range_plot>=binNumTime_new: max_range_plot=binNumTime_new-1
        
        skymaptoplot = torch.t(lossMap_3D_tmp[0,:,:,0:10,int(min_range_plot):int(max_range_plot)].sum(dim=3).sum(dim=2))
        ori = load_ori(str(ori_file2))
        tmiddle=int(t_init)+max_loss_time*binning_time
        m = HealpixMap(nside = 8, coordsys=SpacecraftFrame( attitude = ori.interp_attitude(Time(tmiddle, format='unix')   )))

        for i in range(skymaptoplot.shape[0]):
            for ii in range(skymaptoplot.shape[1]):
                ang1=np.deg2rad(float(ii*(180. / resolutionImage))+1e-4)
                ang2=np.deg2rad(float(i*(360. / resolutionImage))+1e-4)
                m[m.ang2pix(ang1, ang2)]+=skymaptoplot[i][ii]

        plt.figure(figsize=(16.03, 10.41) ) 
        plt.plot(frameNum,lossTensor)
        plt.title('Anomaly detection - Loss curve')
        plt.xlabel("Frame number")
        plt.ylabel('Loss curve')
        plt.savefig(directory_output+loss_file_curve_name+'_ext'+str(n_t)+'.png')
    
        plt.figure(figsize=(16.03, 10.41) ) 
        plt.imshow(skymaptoplot.detach().numpy())
        plt.gca().invert_yaxis() 
        plt.title('LossMap - example; Test set')
        plt.xlabel('Bin X')
        plt.ylabel('Bin Y')
        plt.colorbar()
        plt.savefig(directory_output+loss_file_2d_name+'_ext'+str(n_t)+'.png')
        
        fig,ax = plt.subplots(subplot_kw = {'projection':'mollview', 'coord':'G'})
        m.plot(ax=ax,vmin=0)
        if show_true_position==True:
            ax.scatter(true_l, true_b, marker='*', color='red', s=50, zorder=5, transform=ax.get_transform('world'))
        plt.savefig(directory_output+loss_file_projected_name+'_ext_'+str(n_t)+'.png')
