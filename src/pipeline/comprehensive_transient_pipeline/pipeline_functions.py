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
    from funzioni_comuni import read_cosi_ts_detect,read_base_pipeline_params,read_trigger_content_multiple_yaml,select_data_transient
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    threshold_TS=full_config["general_pipeline_config"]["ts_threshold"]

    nameFiles_TS = []

    for f in os.listdir(directory_output+'timescan/'):
        if f.lower().endswith(".txt") and 'tsdetect' in f:
            fileName=directory_output+'timescan/'+ f
            nameFiles_TS.append(fileName)
        print(f)

    nameFiles_TS_sorted = sorted(
        nameFiles_TS,
        key=lambda f: int(re.findall(r'\d+', f)[-1])
    )
    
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
    from funzioni_comuni import read_cosi_ts_detect,read_base_pipeline_params,read_trigger_content_multiple_yaml,select_data_transient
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

def create_output_files_transient_ext_cnn(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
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
    
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]
    full_config2 = Configurator.open(anomaly_config)
    threshold_loss = full_config2["loss_threshold"]

    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)
    for i in range(len(externalTrigger_start)):
        time_start=str(int(externalTrigger_start[i]))
        time_stop=str(int(externalTrigger_stop[i]))

        AD_tstart,AD_tmax,AD_tstop,AD_maximumloss=read_cosi_AD_detect(directory_output+'output_anomaly_ext_'+str(i)+'.txt')
        CNN_measured_l,CNN_measured_b,CNN_maxumumCTS,CNN_tmax=read_cosi_CNN_detect(directory_output+'output_cnn_ext_'+str(i)+'.txt')

        if AD_maximumloss>float(threshold_loss):
            select_data_transient(cosipy_yaml_input,lib_dir,time_start,time_stop,'/home/gamma/workspace/data/',0,1,time_tot_start,time_tot_stop)

def create_output_files_transient_scan_cnn(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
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
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]

    full_config2 = Configurator.open(anomaly_config)
    threshold_loss = full_config2["loss_threshold"]

    AD_tstart,AD_tmax,AD_tstop,AD_maximumloss=read_cosi_AD_detect(directory_output+'output_anomaly.txt')
    CNN_measured_l,CNN_measured_b,CNN_maxumumCTS,CNN_tmax=read_cosi_CNN_detect(directory_output+'timescan/'+'output_cnn.txt')

    # Anomaly detection + CNN output
    if AD_maximumloss>float(threshold_loss):
        select_data_transient(cosipy_yaml_input,lib_dir,AD_tstart,AD_tstop,'/home/gamma/workspace/data/',1,1,time_tot_start,time_tot_stop)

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
        if f.lower().endswith(".txt") and 'tsdetect' in f:
            fileName=directory_output+'timescan/'+ f
            nameFiles_TS.append(fileName)
            print(f)

    nameFiles_TS_sorted = sorted(
        nameFiles_TS,
        key=lambda f: int(re.findall(r'\d+', f)[-1])
    )
    
    ## Anomaly detection trigger
    AD_tstart,AD_tmax,AD_tstop,AD_maximumloss=read_cosi_AD_detect(directory_output+'output_anomaly.txt')
    CNN_measured_l,CNN_measured_b,CNN_maxumumCTS,CNN_tmax=read_cosi_CNN_detect(directory_output+'timescan/'+'output_cnn.txt')
   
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
