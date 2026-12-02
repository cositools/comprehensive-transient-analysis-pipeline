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

def execute_bindata_grb(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
    import cosipy
    from cosipy.pipeline.task.task import cosi_bindata
    import subprocess
    from yayc import Configurator
    print('Binning source')
    print('TSTART TSTOP  ',time_tot_start,time_tot_stop)
    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_source=full_config["general_pipeline_config"]["t_scan_start_source"]
    t_scan_stop_source=full_config["general_pipeline_config"]["t_scan_stop_source"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    t_range_type=full_config["general_pipeline_config"]["t_range_type"]
    if t_range_type=="full":
        t_scan_start_source=time_tot_start
        t_scan_stop_source=time_tot_stop
        print('Using data full range ',t_scan_start_source,t_scan_stop_source)
        
    args=['--config',cosipy_yaml_input,'--config_group','bindata_soubk','--overwrite', '--suffix','galbk_grbdc3','--output-dir',directory_output,'--tmin', str(t_scan_start_source), '--tmax', str(t_scan_stop_source)]
    cosi_bindata (argv=args)


def execute_bindata_background(cosipy_yaml_input,lib_dir,time_tot_start,time_tot_stop):
    import cosipy
    from cosipy.pipeline.task.task import cosi_bindata
    import subprocess
    from yayc import Configurator
    print('Binning background ')
    print(time_tot_start,time_tot_stop)

    full_config = Configurator.open(cosipy_yaml_input)
    t_scan_start_back=full_config["general_pipeline_config"]["t_scan_start_back"]
    t_scan_stop_back=full_config["general_pipeline_config"]["t_scan_stop_back"]
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    t_range_type=full_config["general_pipeline_config"]["t_range_type"]

    args=['--config',cosipy_yaml_input,'--config_group','bindata_bk','--overwrite', '--suffix','Background_Model','--output-dir',directory_output,'--tmin', str(t_scan_start_back), '--tmax', str(t_scan_stop_back)]
    cosi_bindata (argv=args)
