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

def create_output_files_transient_scan_tsmap(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
    import sys
    import os
    import re
    import json
    from astropy.time import Time
    from astropy.coordinates import SkyCoord
    import astropy.units as u

    sys.path.append(lib_dir)
    from common_utilities import read_cosi_ts_detect,read_base_pipeline_params,read_trigger_content_multiple_yaml,select_data_transient,list_and_sort_files
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    threshold_TS=full_config["general_pipeline_config"]["ts_threshold"]
    
    nameFiles_TS_sorted=list_and_sort_files(directory_output+'timescan/','tsdetect','.txt')

    time_frame=0
    for file in nameFiles_TS_sorted:
        measured_l_tmp,measured_b_tmp,error_coo_tmp,maximumTS_tmp=read_cosi_ts_detect(file)
        timestart=t_scan_start_source + (time_frame*t_scan_delta)
        timestop= timestart + t_scan_delta
        if maximumTS_tmp>float(threshold_TS):
            select_data_transient(cosipy_yaml_input,lib_dir,timestart,timestop,'/home/gamma/workspace/data/',1,0,time_tot_start,time_tot_stop)
        time_frame+=1


def create_output_files_transient_ext_tsmap(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
    import sys
    import os
    import re
    import json
    from astropy.time import Time
    from astropy.coordinates import SkyCoord
    import astropy.units as u

    sys.path.append(lib_dir)
    from common_utilities import read_cosi_ts_detect,read_base_pipeline_params,read_trigger_content_multiple_yaml,select_data_transient
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    threshold_TS=full_config["general_pipeline_config"]["ts_threshold"]

    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)

    for i in range(len(externalTrigger_start)):
        time_start=str(int(externalTrigger_start[i]))
        time_stop=str(int(externalTrigger_stop[i]))
        
        measured_l,measured_b,error_coo,maxumumTS=read_cosi_ts_detect(directory_output+'cosi-tsdetect_'+time_start+'.txt')
        if maxumumTS>float(threshold_TS):
            select_data_transient(cosipy_yaml_input,lib_dir,time_start,time_stop,'/home/gamma/workspace/data/',0,0,time_tot_start,time_tot_stop)

def create_output_files_transient_scan_cnn(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
    import sys
    import os
    import re
    import json
    from astropy.time import Time
    from astropy.coordinates import SkyCoord
    import astropy.units as u

    sys.path.append(lib_dir)
    from common_utilities import read_cosi_ts_detect,read_base_pipeline_params,read_trigger_content_multiple_yaml,select_data_transient,read_cosi_AD_detect,read_cosi_CNN_detect,list_and_sort_files
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]
    cnn_config =full_config["general_pipeline_config"]["cnn_config"]

    full_config2 = Configurator.open(anomaly_config)
    out_file_AD = full_config2["file_out"]
    threshold_loss = full_config2["loss_threshold"]

    full_config3 = Configurator.open(cnn_config)
    out_file_cnn = full_config3["file_out"]
    
    fileList_AD = list_and_sort_files(directory_output,out_file_AD+'_scan_','.txt')
    fileList_cnn = list_and_sort_files(directory_output+'timescan/',out_file_cnn,'.txt')
    for nome_ad, nome_cnn in zip(fileList_AD,fileList_cnn):
        AD_tstart,AD_tmax,AD_tstop,AD_maximumloss=read_cosi_AD_detect(nome_ad)
        CNN_measured_l,CNN_measured_b,CNN_maxumumCTS,CNN_tmax=read_cosi_CNN_detect(nome_cnn)

        # Anomaly detection + CNN output
        if AD_maximumloss>float(threshold_loss):
            select_data_transient(cosipy_yaml_input,lib_dir,AD_tstart,AD_tstop,'/home/gamma/workspace/data/',1,1,time_tot_start,time_tot_stop)

def create_output_files_transient_ext_cnn(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
    import sys
    import os
    import re
    import json
    from astropy.time import Time
    from astropy.coordinates import SkyCoord
    import astropy.units as u

    sys.path.append(lib_dir)
    from common_utilities import read_cosi_ts_detect,read_base_pipeline_params,read_trigger_content_multiple_yaml,select_data_transient,read_cosi_AD_detect,read_cosi_CNN_detect
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    cnn_config =full_config["general_pipeline_config"]["cnn_config"]
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]
    
    full_config2 = Configurator.open(anomaly_config)
    out_file_AD = full_config2["file_out"]
    threshold_loss = full_config2["loss_threshold"]

    full_config3 = Configurator.open(cnn_config)
    out_file_cnn = full_config3["file_out"]

    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)
    for i in range(len(externalTrigger_start)):
        time_start=str(int(externalTrigger_start[i]))
        time_stop=str(int(externalTrigger_stop[i]))

        AD_tstart,AD_tmax,AD_tstop,AD_maximumloss=read_cosi_AD_detect(directory_output+out_file_AD+'_ext_'+str(i)+'.txt')
        CNN_measured_l,CNN_measured_b,CNN_maxumumCTS,CNN_tmax=read_cosi_CNN_detect(directory_output+out_file_cnn+'_ext_'+str(i)+'.txt')

        if AD_maximumloss>float(threshold_loss):
            select_data_transient(cosipy_yaml_input,lib_dir,time_start,time_stop,'/home/gamma/workspace/data/',0,1,time_tot_start,time_tot_stop)

