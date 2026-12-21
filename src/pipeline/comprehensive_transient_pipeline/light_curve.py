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

def basic_light_curve(cosipy_yaml_input,lib_dir):
    import cosipy
    import sys
    sys.path.append(lib_dir)
    from yayc import Configurator
    from histpy import Histogram
    import matplotlib.pyplot as plt
    full_config = Configurator.open(cosipy_yaml_input)
    directory_output =full_config["general_pipeline_config"]["directory_output"]
    anomaly_config =full_config["general_pipeline_config"]["anomaly_config"]
    simple_light_curve=full_config["general_pipeline_config"]["simple_light_curve"]
    
    full_config2 = Configurator.open(anomaly_config)
    input_file_name = full_config2["input_file"]

    data_full     = Histogram.open(str(input_file_name))
    binNumTime = int(data_full.project('Time').nbins)
    histo_time = data_full.project('Time')
    fig, ax = plt.subplots()
    histo_time.plot(ax=ax)   
    fig.savefig(directory_output+simple_light_curve, dpi=300)
