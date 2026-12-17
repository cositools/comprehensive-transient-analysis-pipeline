import sys
sys.path.append("/home/gamma/airflow/modules")
from datetime import datetime
from cosidag import COSIDAG
from cosidag import cfg
from airflow.operators.empty import EmptyOperator
from airflow.operators.python import ExternalPythonOperator,BranchPythonOperator
from numpy import ndarray
from airflow.utils.trigger_rule import TriggerRule
from airflow.utils.task_group import TaskGroup

def monitor_data():
    directory_monitor = "/home/gamma/workspace/data/obs/"
    return directory_monitor

def build_custom(dag):
    # ==============================================
    # 1. External interpreters + library dirs (same conventions as other DAGs)
    # ==============================================
    EXTERNAL_PYTHON_COSIPY = cfg("EXTERNAL_PYTHON_COSIPY", "/home/gamma/envs/cosipy/bin/python")
    LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE = cfg(
        "COMPREHENSIVE_LIB_DIR",
        "/home/gamma/airflow/pipeline/comprehensive-transient-analysis-pipeline.cfmodule/comprehensive_transient_pipeline/",
    )

    cosipy_yaml_input_file_first = "/home/gamma/workspace/data/pipeline_Comprehensive_GCT.yaml"
    
    #######################################
    # full-sky light curve
    def light_curve(config_path: str, lib_dir: str):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from light_curve import basic_light_curve
        basic_light_curve(config_path,lib_dir)

    ged_light_curve = ExternalPythonOperator(
        task_id="basic_light_curve",
        python=EXTERNAL_PYTHON_COSIPY,
        python_callable=light_curve,
        op_kwargs={
            "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
            "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
        },
        dag=dag,
    )

    #######################################
    # bin source file
    def binning_data(config_path: str, lib_dir: str,t_start: int,t_stop: int):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from binning_data import execute_bindata_grb
        execute_bindata_grb(config_path,lib_dir,t_start,t_stop)
        
    #######################################
    # bin background file
    def binning_data_bk(config_path: str, lib_dir: str,t_start: int,t_stop: int):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from binning_data import execute_bindata_background
        execute_bindata_background(config_path,lib_dir,t_start,t_stop)
    
    #######################################
    # TS map scan
    def ts_map_scan(config_path: str, lib_dir: str,t_start: int,t_stop: int):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from ts_map import execute_tsmap_scan
        execute_tsmap_scan(config_path,lib_dir,t_start,t_stop)
    
    #######################################
    # TS map external
    def ts_map_external(config_path: str, lib_dir: str):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from ts_map import execute_tsmap_external
        execute_tsmap_external(config_path,lib_dir)
    
    #######################################
    # Check for external triggers
    def check_external_task(config_path: str, lib_dir: str,ext_trigg_list_num: int):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)
        print('External trigger number ',ext_trigg_list_num)
        if int(ext_trigg_list_num)>0:
            return "join3"
        else:
            return None
    
    check_external_funct = BranchPythonOperator(
        task_id="check_external_trigg",
        python_callable=check_external_task,
        op_kwargs={
            "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
            "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
            "ext_trigg_list_num": "{{ ti.xcom_pull(task_ids='define_day_config')[4] }}",

        },
    )
        
    #######################################
    # Spectral fit 
    def execute_spectral_fit(config_path: str, lib_dir: str,model_fit: int, scan_flag: int, flag_CNN_in: int,t_start: int,t_stop: int):
        import sys
        sys.path.append(lib_dir)
        from spectral_fit import execute_threemlfit
        execute_threemlfit(config_path,lib_dir,model_fit,scan_flag,flag_CNN_in,t_start,t_stop)
    
    #######################################
    # Build imaging pdf
    def build_pdf(config_path: str, lib_dir: str):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from save_pdf import build_pdf_file
        build_pdf_file(config_path,lib_dir)
    
    build_pdf_task = ExternalPythonOperator(
        task_id="Build_pdf",
        python=EXTERNAL_PYTHON_COSIPY,
        python_callable=build_pdf,
        op_kwargs={
            "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
            "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
        },
        dag=dag,
    )
    
    #######################################
    # Build spectral fit pdf
    def build_spectral_pdf(config_path: str, lib_dir: str,model_merge: str):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from save_spectralfit import build_spectral_fit
        build_spectral_fit(config_path,lib_dir,model_merge)
    
    #######################################
    # Build alert file
    def build_alert_file(config_path: str, lib_dir: str):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from pipeline_functions import prepare_alert_external
        prepare_alert_external(config_path,lib_dir)

    build_alert_task = ExternalPythonOperator(
        task_id="Build_alert",
        python=EXTERNAL_PYTHON_COSIPY,
        python_callable=build_alert_file,
        op_kwargs={
            "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
            "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
        },
        dag=dag,
    )
    
    #######################################
    # Build quick alert file scan tsmap
    def build_alert_quick_scan_ts(config_path: str, lib_dir: str):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from pipeline_functions import prepare_alert_quick_response
        prepare_alert_quick_response(config_path,lib_dir,"scan_ts")
    
    #######################################
    # Build quick alert file external tsmap
    def build_alert_quick_ext_ts(config_path: str, lib_dir: str):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from pipeline_functions import prepare_alert_quick_response
        prepare_alert_quick_response(config_path,lib_dir,"ext_ts")
    
    # Build quick alert file scan tsmap
    def build_alert_quick_scan_cnn(config_path: str, lib_dir: str):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from pipeline_functions import prepare_alert_quick_response
        prepare_alert_quick_response(config_path,lib_dir,"scan_cnn")
    
    # Build quick alert file scan tsmap
    def build_alert_quick_ext_cnn(config_path: str, lib_dir: str):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from pipeline_functions import prepare_alert_quick_response
        prepare_alert_quick_response(config_path,lib_dir,"ext_cnn")
    
    # redefine config for specific data download
    def redefine_config(config_path: str, lib_dir: str,dir_mon: str):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from pipeline_functions import define_day_config
        return define_day_config(config_path,lib_dir,dir_mon)
    
    define_config = ExternalPythonOperator(
        task_id="define_day_config",
        python=EXTERNAL_PYTHON_COSIPY,
        python_callable=redefine_config,
        op_kwargs={
            "config_path": cosipy_yaml_input_file_first,
            "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
            "dir_mon": monitor_data(),
        },
        dag=dag,
    )
    
    #######################################
    # Clean up and format
    def cleanup_funct(config_path: str, lib_dir: str):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from pipeline_functions import cleanup_and_format
        cleanup_and_format(config_path,lib_dir)

    cleanup_task = ExternalPythonOperator(
        task_id="Cleanup_function",
        python=EXTERNAL_PYTHON_COSIPY,
        python_callable=cleanup_funct,
        op_kwargs={
            #"config_path": cosipy_yaml_input_file_first,
            "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
            "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
        },
        dag=dag,
    )
    
    #######################################
    # Anomaly detection
    def transient_id_anomaly(config_path: str, lib_dir: str,t_start: int,t_stop: int):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from anomaly_detection import anomaly_detection_autoencoder
        anomaly_detection_autoencoder(config_path,lib_dir,t_start,t_stop)
    
    #######################################
    # Anomaly detection - EXTERNAL
    def transient_id_anomaly_ext(config_path: str, lib_dir: str,t_start: int,t_stop: int):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from anomaly_detection import anomaly_detection_autoencoder_ext
        anomaly_detection_autoencoder_ext(config_path,lib_dir,t_start,t_stop)
            
    #######################################
    # CNN localization
    def localization_cnn(config_path: str, lib_dir: str,t_start: int,t_stop: int):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from cnn_localization import cnn_locate
        cnn_locate(config_path,lib_dir,t_start,t_stop)
    
    #######################################
    # CNN localization
    def localization_cnn_ext(config_path: str, lib_dir: str,t_start: int,t_stop: int):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from cnn_localization import cnn_locate_ext
        cnn_locate_ext(config_path,lib_dir,t_start,t_stop)
        
    #######################################
    #  save transient fits files
    def transient_fits_save_scan_tsmap(config_path: str, lib_dir: str,time_tot_start: int,time_tot_stop: int):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from create_output_fits import create_output_files_transient_scan_tsmap
        create_output_files_transient_scan_tsmap(config_path,lib_dir,time_tot_start,time_tot_stop)
        
    #######################################
    #  save transient fits files
    def transient_fits_save_ext_tsmap(config_path: str, lib_dir: str,time_tot_start: int,time_tot_stop: int):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from create_output_fits import create_output_files_transient_ext_tsmap
        create_output_files_transient_ext_tsmap(config_path,lib_dir,time_tot_start,time_tot_stop)

    #######################################
    #  save transient fits files
    def transient_fits_save_scan_cnn(config_path: str, lib_dir: str,time_tot_start: int,time_tot_stop: int):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from create_output_fits import create_output_files_transient_scan_cnn
        create_output_files_transient_scan_cnn(config_path,lib_dir,time_tot_start,time_tot_stop)

    #######################################
    #  save transient fits files
    def transient_fits_save_ext_cnn(config_path: str, lib_dir: str,time_tot_start: int,time_tot_stop: int):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from create_output_fits import create_output_files_transient_ext_cnn
        create_output_files_transient_ext_cnn(config_path,lib_dir,time_tot_start,time_tot_stop)    

    #######################################
    #  post process
    def post_process_funct(config_path: str, lib_dir: str,monit_dir: str):
        import os
        import sys
        import yaml
        sys.path.append(lib_dir)

        from pipeline_functions import post_process_f
        post_process_f(config_path,lib_dir,monit_dir)
    
    post_process = ExternalPythonOperator(
        task_id="post_process",
        python=EXTERNAL_PYTHON_COSIPY,
        python_callable=post_process_funct,
        op_kwargs={
            "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
            "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
            "monit_dir": monitor_data(),
        },
        dag=dag,
    )
    
    
    #######################################
    join = EmptyOperator(task_id="join")
    join2 = EmptyOperator(task_id="join2")
    join3 = EmptyOperator(task_id="join3")


    #######################################
    # Task groups definition
    #######################################

    #######################################
    # Binning
    with TaskGroup("bin_all", tooltip="Bins data and background",dag=dag) as bin_all:
        ged_data_binning = ExternalPythonOperator(
            task_id="Data_Binning",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=binning_data,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                "t_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                "t_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
            },
            dag=dag,
        )

        ged_data_binning_bk = ExternalPythonOperator(
            task_id="Background_Binning",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=binning_data_bk,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                "t_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                "t_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
                
            },
            dag=dag,
        )
        [ged_data_binning,ged_data_binning_bk]

    #######################################
    # Scan TS task group definition
    with TaskGroup("TS_scan", tooltip="TS scan group",dag=dag) as ts_scan:
        ged_ts_map_scan = ExternalPythonOperator(
            task_id="TSMap_scan",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=ts_map_scan,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                "t_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                "t_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
            },
            dag=dag,
        )
        
        fittask_scan = []
        for i in range(2):
            modelname=""
            if i==0:
                modelname="fit_spectrum_pw_scan"
            if i==1:
                modelname="fit_spectrum_band_scan"

            t = ExternalPythonOperator(
                task_id=modelname,
                python=EXTERNAL_PYTHON_COSIPY,  # Specifica l'interprete dell'ambiente cosipy
                python_callable=execute_spectral_fit,
                op_kwargs={
                    "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                    "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                    "model_fit": i,
                    "scan_flag": 1,
                    "flag_CNN_in": 0,
                    "t_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                    "t_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
                },
                
            )
            fittask_scan.append(t)
        
        save_fits_scan_tsmap = ExternalPythonOperator(
            task_id="save_transient_fits_scan_tsmap",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=transient_fits_save_scan_tsmap,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                "time_tot_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                "time_tot_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
            },
            dag=dag,
        )

        build_alert_quick_task_scan_ts= ExternalPythonOperator(
            task_id="Build_alert_quick_task_scan_ts",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=build_alert_quick_scan_ts,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
            },
            dag=dag,
        )
        
        ged_ts_map_scan>>fittask_scan>>save_fits_scan_tsmap>>build_alert_quick_task_scan_ts

    #######################################
    # Scan Neural Networks task group definition
    with TaskGroup("NN_scan", tooltip="NN scan group",dag=dag) as nn_scan:
        transient_id_anomaly_task = ExternalPythonOperator(
            task_id="AnomalyDetection",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=transient_id_anomaly,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                "t_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                "t_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
            },
            dag=dag,
        )

        localization_cnn_task = ExternalPythonOperator(
            task_id="CNN_localization",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=localization_cnn,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                "t_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                "t_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",  
            },
            dag=dag,
        )

        fittask_CNN = []
        for i in range(2):
            modelname=""
            if i==0:
                modelname="fit_spectrum_pw_CNN"
            if i==1:
                modelname="fit_spectrum_band_CNN"
            
            t = ExternalPythonOperator(
                task_id=modelname,
                python=EXTERNAL_PYTHON_COSIPY,  # Specifica l'interprete dell'ambiente cosipy
                python_callable=execute_spectral_fit,
                op_kwargs={
                    "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                    "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                    "model_fit": i,
                    "scan_flag": 1,
                    "flag_CNN_in": 1,
                    "t_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                    "t_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
                },
                
            )
            fittask_CNN.append(t)
            
        save_fits_scan_cnn = ExternalPythonOperator(
            task_id="save_transient_fits_scan_cnn",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=transient_fits_save_scan_cnn,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                "time_tot_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                "time_tot_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
            },
            dag=dag,
        )

        build_alert_quick_task_scan_cnn= ExternalPythonOperator(
            task_id="Build_alert_quick_task_scan_cnn",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=build_alert_quick_scan_cnn,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
            },
            dag=dag,
        )
        
        transient_id_anomaly_task>>localization_cnn_task>>fittask_CNN>>save_fits_scan_cnn>>build_alert_quick_task_scan_cnn

    # External TSMap task group definition
    with TaskGroup("TS_external", tooltip="TSMap external group",dag=dag) as ts_ext:
        ged_ts_map_external = ExternalPythonOperator(
            task_id="TSMap_external",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=ts_map_external,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
            },
            dag=dag,
        )

        fittask_externaltrigger = []
        for i in range(2):
            modelname=""
            if i==0:
                modelname="fit_spectrum_pw_externaltrigger"
            if i==1:
                modelname="fit_spectrum_band_externaltrigger"

            t = ExternalPythonOperator(
                task_id=modelname,
                python=EXTERNAL_PYTHON_COSIPY,  # Specifica l'interprete dell'ambiente cosipy
                python_callable=execute_spectral_fit,
                op_kwargs={
                    "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                    "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                    "model_fit": i,
                    "scan_flag": 0,
                    "flag_CNN_in": 0,
                    "t_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                    "t_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
                },
            )
            fittask_externaltrigger.append(t)

        save_fits_ext_tsmap = ExternalPythonOperator(
            task_id="save_transient_fits_ext_tsmap",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=transient_fits_save_ext_tsmap,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                "time_tot_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                "time_tot_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
            },
            dag=dag,
        )

        build_alert_quick_task_ext_ts= ExternalPythonOperator(
            task_id="Build_alert_quick_task_ext_ts",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=build_alert_quick_ext_ts,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
            },
            dag=dag,
        )
        
        ged_ts_map_external>>fittask_externaltrigger>>save_fits_ext_tsmap>>build_alert_quick_task_ext_ts

    #######################################
    # External NN task group definition
    with TaskGroup("NN_external", tooltip="Neural Network external group",dag=dag) as nn_ext:
        transient_id_anomaly_task_ext = ExternalPythonOperator(
            task_id="AnomalyDetectionExternal",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=transient_id_anomaly_ext,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                "t_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                "t_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
            },
            dag=dag,
        )

        localization_cnn_task_ext = ExternalPythonOperator(
            task_id="CNN_localization_ext",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=localization_cnn_ext,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                "t_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                "t_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",       
            },
            dag=dag,
        )
        
        fittask_CNN2 = []
        for i in range(2):
            modelname=""
            if i==0:
                modelname="fit_spectrum_pw_CNN_ext"
            if i==1:
                modelname="fit_spectrum_band_CNN_ext"

            t = ExternalPythonOperator(
                task_id=modelname,
                python=EXTERNAL_PYTHON_COSIPY,  # Specifica l'interprete dell'ambiente cosipy
                python_callable=execute_spectral_fit,
                op_kwargs={
                    "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                    "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                    "model_fit": i,
                    "scan_flag": 0,
                    "flag_CNN_in": 1,
                    "t_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                    "t_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
                },
                
            )
            fittask_CNN2.append(t)

        save_fits_ext_cnn = ExternalPythonOperator(
            task_id="save_transient_fits_ext_cnn",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=transient_fits_save_ext_cnn,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                "time_tot_start": "{{ ti.xcom_pull(task_ids='define_day_config')[1] }}",
                "time_tot_stop": "{{ ti.xcom_pull(task_ids='define_day_config')[2] }}",
            },
            dag=dag,
        )

        build_alert_quick_task_ext_cnn= ExternalPythonOperator(
            task_id="Build_alert_quick_task_ext_cnn",
            python=EXTERNAL_PYTHON_COSIPY,
            python_callable=build_alert_quick_ext_cnn,
            op_kwargs={
                "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
            },
            dag=dag,
        )
     
        transient_id_anomaly_task_ext>>localization_cnn_task_ext>>fittask_CNN2>>save_fits_ext_cnn>>build_alert_quick_task_ext_cnn
        
    #######################################
    # Creates spectral fit pdf
    with TaskGroup("merge_spectral_fit", tooltip="Merging spectral fit tasks",dag=dag) as spectral_task:
        merge_spectral_fit_multiple = []
        for i in range(2):
            modelname=""
            if i==0:
                modelname="pw"
            if i==1:
                modelname="band"

            t = ExternalPythonOperator(
                task_id='merge_spectral_fit_plots_'+modelname,
                python=EXTERNAL_PYTHON_COSIPY,
                python_callable=build_spectral_pdf,
                op_kwargs={
                    "config_path": "{{ ti.xcom_pull(task_ids='define_day_config')[0] }}",
                    "lib_dir": LIB_DIR_COMPREHENSIVE_TRANSIENT_PIPELINE,
                    "model_merge": modelname
                },
            )
            merge_spectral_fit_multiple.append(t)
    
    #######################################
    ######### wiring definition #####    
    define_config>>cleanup_task>>bin_all>>join
    join>>[ts_scan,nn_scan,check_external_funct]
    ts_scan>>join2
    nn_scan>>join2
    check_external_funct>>join3
    join3>>[ts_ext,nn_ext]
    ts_ext>>join2
    nn_ext>>join2
    join2>>ged_light_curve>>build_pdf_task>>spectral_task>>build_alert_task>>post_process    
    ################################
    
    
with COSIDAG(
    dag_id="Comprehensive_GCT",
    schedule_interval=None,
    start_date=datetime(2025, 1, 1),
    monitoring_folders=[monitor_data()],
    file_patterns={
        "grb_file": "data_grbdc3_full.fits"
    },
    select_policy="latest_mtime",
    only_basename="gct",
    prefer_deepest=True,
    idle_seconds=5,
    level=3,
    build_custom=build_custom,
    tags=["example"],

):
    pass
