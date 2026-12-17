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

def execute_tsmap_scan(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
    import cosipy
    import subprocess
    from contextlib import redirect_stdout
    from cosipy.pipeline.task.task import cosi_tsdetect
    from yayc import Configurator
    import sys
    sys.path.append(lib_dir)

    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    t_range_type=full_config["general_pipeline_config"]["t_range_type"]
    t_scan_delta=full_config["general_pipeline_config"]["t_scan_delta"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    
    if t_range_type=="full":
        t_scan_start_source=time_tot_start
        t_scan_stop_source=time_tot_stop
        print('Using data full range ',t_scan_start_source,t_scan_stop_source)

    subprocess.run('mkdir '+directory_output+'timescan', shell=True)

    fileNum=0
    print('|||||||||||||||||||||||||||||||||||||||||||||||',t_scan_start_source,t_scan_stop_source,t_scan_delta)
    for time in range(t_scan_start_source,t_scan_stop_source-t_scan_delta,t_scan_delta):
        outputFile=directory_output+'timescan/cosi-tsdetect_' + str(time) + '.txt'
        newpngFileName=directory_output+'timescan/raw_ts_' + str(time) + '.png'
        
        newfitsFileName=directory_output+'timescan/raw_ts_' + str(time) + '.fits'
        tstart=time
        tstop=time+t_scan_delta
        print('################ ',time,tstart,tstop)
        args=['--config',cosipy_yaml_input,'--output-dir',directory_output+'timescan','--overwrite','--tstart', str(tstart), '--tstop', str(tstop)]
        with open(outputFile, "w") as f:
            with redirect_stdout(f):
                cosi_tsdetect (argv=args)
                subprocess.run('mv '+directory_output+'timescan/raw_ts.png '+newpngFileName, shell=True)
                subprocess.run('mv '+directory_output+'timescan/raw_ts.fits '+newfitsFileName, shell=True)
        fileNum+=1

def execute_tsmap_external(cosipy_yaml_input,lib_dir):
    import cosipy
    from contextlib import redirect_stdout
    from cosipy.pipeline.task.task import cosi_tsdetect
    import subprocess
    
    import sys
    sys.path.append(lib_dir)

    from common_utilities import read_trigger_content_multiple_yaml
    
    from yayc import Configurator
    full_config = Configurator.open(cosipy_yaml_input)
    trigger_list=full_config["general_pipeline_config"]["external_trigger_list"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]

    externalTrigger_start,externalTrigger_stop,flag_trigger = read_trigger_content_multiple_yaml(lib_dir,trigger_list)

    for numFileTrigg in range(flag_trigger):
        externalTrigger_start_tmp=int(externalTrigger_start[numFileTrigg])
        externalTrigger_stop_tmp=int(externalTrigger_stop[numFileTrigg])
        print(externalTrigger_start_tmp,externalTrigger_stop_tmp)
        
        outputFile=directory_output+'cosi-tsdetect_' + str(externalTrigger_start_tmp) + '.txt'
        newpngFileName=directory_output+'raw_ts_' + str(externalTrigger_start_tmp) + '.png'
        newfitsFileName=directory_output+'raw_ts_' + str(externalTrigger_start_tmp) + '.fits'

        args=['--config',cosipy_yaml_input,'--output-dir',directory_output,'--overwrite','--tstart', str(externalTrigger_start_tmp), '--tstop', str(externalTrigger_stop_tmp)]
        with open(outputFile, "w") as f:
            with redirect_stdout(f):
                cosi_tsdetect (argv=args)
                subprocess.run('mv '+directory_output+'raw_ts.png '+newpngFileName, shell=True)
                subprocess.run('mv '+directory_output+'raw_ts.fits '+newfitsFileName, shell=True)
