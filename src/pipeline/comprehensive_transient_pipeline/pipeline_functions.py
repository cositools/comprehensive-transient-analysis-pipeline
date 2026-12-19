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

def prepare_alert_external(cosipy_yaml_input,lib_dir):
    import sys
    import os
    import re
    import json
    from astropy.time import Time
    from astropy.coordinates import SkyCoord
    import astropy.units as u

    sys.path.append(lib_dir)
    from common_utilities import read_cosi_ts_detect,read_base_pipeline_params,read_trigger_content_multiple_yaml,read_cosi_AD_detect,read_cosi_CNN_detect,list_and_sort_files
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
    out_file_AD = full_config2["file_out"]

    cnn_config =full_config["general_pipeline_config"]["cnn_config"]
    full_config3 = Configurator.open(cnn_config)
    out_file_cnn = full_config3["file_out"]

    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)
    
    nameFiles_TS = []
    trigger_TS = []
    trigger_l = []
    trigger_b = []

    nameFiles_TS_sorted=list_and_sort_files(directory_output+'timescan/','tsdetect','.txt')
    
    ## Anomaly detection trigger; Scan
    fileList_AD = list_and_sort_files(directory_output,out_file_AD+'_scan_','.txt')
    fileList_cnn = list_and_sort_files(directory_output+'timescan/',out_file_cnn,'.txt')
    start_AD_list = []
    stop_AD_list = []
    max_AD_list=[]
    cnn_l_list=[]
    cnn_b_list=[]
    for nome_ad, nome_cnn in zip(fileList_AD,fileList_cnn):
        AD_tstart,AD_tmax,AD_tstop,AD_maximumloss=read_cosi_AD_detect(nome_ad)
        CNN_measured_l,CNN_measured_b,CNN_maxumumCTS,CNN_tmax=read_cosi_CNN_detect(nome_cnn)
        start_AD_list.append(AD_tstart)
        stop_AD_list.append(AD_tstop)
        max_AD_list.append(AD_maximumloss)
        cnn_l_list.append(CNN_measured_l)
        cnn_b_list.append(CNN_measured_b)

    ## Anomaly detection trigger; External
    fileList_AD2 = list_and_sort_files(directory_output,out_file_AD+'_ext_','.txt')
    fileList_cnn2 = list_and_sort_files(directory_output,out_file_cnn,'.txt')
    start_AD_list2 = []
    stop_AD_list2 = []
    max_AD_list2=[]
    cnn_l_list2=[]
    cnn_b_list2=[]
    for nome_ad, nome_cnn in zip(fileList_AD2,fileList_cnn2):
        AD_tstart,AD_tmax,AD_tstop,AD_maximumloss=read_cosi_AD_detect(nome_ad)
        CNN_measured_l,CNN_measured_b,CNN_maxumumCTS,CNN_tmax=read_cosi_CNN_detect(nome_cnn)
        start_AD_list2.append(AD_tstart)
        stop_AD_list2.append(AD_tstop)
        max_AD_list2.append(AD_maximumloss)
        cnn_l_list2.append(CNN_measured_l)
        cnn_b_list2.append(CNN_measured_b)
        
    triggertype="NONE"
    first_time=1e20
    first_latitude=0
    first_longitude=0
    with open(directory_output+"Pseudo_alert.txt", "w") as f:
        print('Alert from TSMap external trigger ',file=f)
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
        print('Alert from Anomaly detection + CNN; Scan ',file=f)
        for ind in range(len(start_AD_list)):
            if max_AD_list[ind]>float(threshold_loss):
                print('timeStart ',start_AD_list[ind],file=f)
                print('timeStop ',stop_AD_list[ind],file=f)
                print('Galactic_long ',cnn_l_list[ind],file=f)
                print('Galactic_lat ',cnn_b_list[ind],file=f)
                print('MaxLoss ',max_AD_list[ind],file=f)
                print('',file=f)

        print('',file=f)
        print('#############################',file=f)
        print('Alert from Anomaly detection + CNN; Ext ',file=f)
        for ind in range(len(start_AD_list2)):
            if max_AD_list2[ind]>float(threshold_loss):
                print('timeStart ',start_AD_list2[ind],file=f)
                print('timeStop ',stop_AD_list2[ind],file=f)
                print('Galactic_long ',cnn_l_list2[ind],file=f)
                print('Galactic_lat ',cnn_b_list2[ind],file=f)
                print('MaxLoss ',max_AD_list2[ind],file=f)
                print('',file=f)

########################################
def prepare_alert_quick_response(cosipy_yaml_input,lib_dir,input_method):
    import sys
    import os
    import re
    import json
    from astropy.time import Time
    from astropy.coordinates import SkyCoord
    import astropy.units as u

    sys.path.append(lib_dir)
    from common_utilities import read_cosi_ts_detect,read_base_pipeline_params,read_trigger_content_multiple_yaml,read_cosi_AD_detect,read_cosi_CNN_detect,produce_alert_json,list_and_sort_files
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
    out_file_AD = full_config2["file_out"]
    threshold_loss = full_config2["loss_threshold"]

    cnn_config =full_config["general_pipeline_config"]["cnn_config"]
    full_config3 = Configurator.open(cnn_config)
    out_file_cnn = full_config3["file_out"]

    nameFiles_TS = []
    trigger_TS = []
    trigger_l = []
    trigger_b = []
    if input_method=="scan_ts":

        nameFiles_TS_sorted=list_and_sort_files(directory_output+'timescan/','tsdetect','.txt')
        time_frame=0
        for file in nameFiles_TS_sorted:
            measured_l_tmp,measured_b_tmp,error_coo_tmp,maxumumTS_tmp=read_cosi_ts_detect(file)
            timestart=t_scan_start_source + (time_frame*t_scan_delta)
            timestop= timestart + t_scan_delta
            if maxumumTS_tmp>float(threshold_TS):
                produce_alert_json(directory_output+'gcn.notices.cosi.scan_TS_'+str(int(timestart))+'.json',timestart,input_method,measured_l_tmp,measured_b_tmp)
            time_frame+=1.
    
    if input_method=="scan_cnn":
        ## Anomaly detection trigger
        fileList_AD = list_and_sort_files(directory_output,out_file_AD+'_scan_','.txt')
        fileList_cnn = list_and_sort_files(directory_output+'timescan/',out_file_cnn,'.txt')
        for nome_ad, nome_cnn in zip(fileList_AD,fileList_cnn):
            AD_tstart,AD_tmax,AD_tstop,AD_maximumloss=read_cosi_AD_detect(nome_ad)
            CNN_measured_l,CNN_measured_b,CNN_maximumCTS,CNN_tmax=read_cosi_CNN_detect(nome_cnn)
            if AD_maximumloss>threshold_loss:
                produce_alert_json(directory_output+'gcn.notices.cosi.scan_CNN_'+str(int(CNN_tmax))+'.json',CNN_tmax,input_method,CNN_measured_l,CNN_measured_b)

    if input_method=="ext_cnn" or input_method=="ext_ts":
        numext=0
        externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)
        for i in range(len(externalTrigger_start)):
            time_start=str(int(externalTrigger_start[i]))
            time_stop=str(int(externalTrigger_stop[i]))
            
            if input_method=="ext_ts":
                measured_l,measured_b,error_coo,maxumumTS=read_cosi_ts_detect(directory_output+'cosi-tsdetect_'+time_start+'.txt')
                if maxumumTS>float(threshold_TS):
                    produce_alert_json(directory_output+'gcn.notices.cosi.ext_ts_'+str(int(time_start))+'.json',time_start,input_method,measured_l,measured_b)
                
            elif input_method=="ext_cnn":
                AD_tstart,AD_tmax,AD_tstop,AD_maximumloss=read_cosi_AD_detect(directory_output+out_file_AD+'_ext_'+str(numext)+'.txt')
                CNN_measured_l,CNN_measured_b,CNN_maximumCTS,CNN_tmax=read_cosi_CNN_detect(directory_output+out_file_cnn+'_ext_'+str(numext)+'.txt')
                if AD_maximumloss>threshold_loss:
                    produce_alert_json(directory_output+'gcn.notices.cosi.ext_CNN_'+str(int(CNN_tmax))+'.json',CNN_tmax,input_method,CNN_measured_l,CNN_measured_b)
                
            numext+=1
def cleanup_and_format(cosipy_yaml_input,lib_dir):
    # some cleanup and some service directory creation
    
    from PIL import Image,ImageDraw,ImageFont
    import numpy as np
    import cosipy
    from contextlib import redirect_stdout
    import sys
    import subprocess
    sys.path.append(lib_dir)
    from common_utilities import read_base_pipeline_params,read_trigger_content_multiple_yaml,check_start_stop_time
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

    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]
    full_config2 = Configurator.open(anomaly_config)
    out_file_AD = full_config2["file_out"]

    cnn_config =full_config["general_pipeline_config"]["cnn_config"]
    full_config3 = Configurator.open(cnn_config)
    out_file_cnn = full_config3["file_out"]
    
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
    fileName_toClean = directory_output+out_file_AD+"*.txt"
    subprocess.run('mv ' + fileName_toClean + ' '+directory_output+'../../previous/products/',shell=True)
    fileName_toClean = directory_output+out_file_cnn+"*.txt"
    subprocess.run('mv ' + fileName_toClean + ' '+directory_output+'../../previous/products/',shell=True)
    

def define_day_config(cosipy_yaml_input,lib_dir,dir_mon):
    # reads some standard configuration file, defines a specific format and saves the file
    import yaml
    import io
    from common_utilities import change_yaml_file,extract_date_strings,check_start_stop_time,change_single_level_sub_files
    new_year,new_year_short,new_month,new_day,new_fraction=extract_date_strings(dir_mon)
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    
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
