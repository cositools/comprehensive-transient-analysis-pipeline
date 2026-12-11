import json
import base64
from datetime import datetime, timezone
from jsonschema import validate, ValidationError

def json_groundsearch(trigger_time: str,
                      tense: str,
                      detector: str,
                      event_name: str,
                      event_id: str,
                      class_event: str,
                      notice_number: int,
                      ra: float,
                      dec: float,
                      ) -> dict:
    
    alert_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    notice_data={
        "$schema": "https://gcn.nasa.gov/schema/main/gcn/notices/cosi/alert.schema.json",
        "alert_datetime": str(alert_time),
        "alert_tense": tense,
        "alert_type": "initial",
        "mission": "COSI",
        "instrument": detector,
        "messenger": "EM",
        "record_number": 1,
        "trigger_time": str(trigger_time),
        "event_name": event_name,
        "id": event_id,
        "ref_type": class_event,
        "ref_instrument": "COSI"+detector,
        "ref_ID": event_id,
        "reference": { "gcn.notices": notice_number},
        "data_archive_page": "https://heasarc.gsfc.nasa.gov/cosi/groundsearch/270930B/",
        "ra": ra,
        "dec": dec,
        "ra_dec_error": [0., 0., 0.],
        "containment_probability": 0.9,
        "systematic_included": False,
        "healpix_url": "https://heasarc.gsfc.nasa.gov/cosi/groundsearch/270930B/270930B_locmap.fits",
        "trigger_type": "",
        "image_snr": None,
        "image_duration": None,
        "image_energy_range": [None, None],
        "classification": { "GRB": 0., "SGR": 0., "Local Particles": 0 },
        "prob_short": 0.,
        "gct_snr": 0.,
        "t90": 0.,
        "t90_error": [0.],
        "best_fit_model": "TBD",
        "cutoff_power_law": {
            "index": 0.,
            "ecut": 0.0,
            "amplitude": 0.
        },
        "polarization_candidate": False
    }
    return notice_data

def json_alertupdate(trigger_time: str,
                      tense: str,
                      alert_type: str,
                      detector: str,
                      event_name: str,
                      event_id: str,
                      class_event: str,
                      notice_number: int,
                      ra: float,
                      dec: float,
                      ) -> dict:
    
    alert_time = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    notice_data={
        "$schema": "https://gcn.nasa.gov/schema/main/gcn/notices/cosi/alert.schema.json",
        "alert_datetime":  str(alert_time),
        "alert_tense": tense,
        "alert_type": alert_type,
        "mission": "COSI",
        "instrument": detector,
        "messenger": "EM",
        "record_number": 2,
        "trigger_time": str(trigger_time),
        "event_name": event_name,
        "id": event_id,
        "data_archive_page": "https://heasarc.gsfc.nasa.gov/cosi/trigger/270914141/",
        "ra": ra,
        "dec": dec,
        "ra_dec_error": [0., 0., 0.],
        "containment_probability": 0.,
        "systematic_included": False,
        "healpix_url": "https://heasarc.gsfc.nasa.gov/cosi/trigger/270914141/update/270914141_locmap.fits",
        "trigger_type": "Type",
        "rate_snr": 0.,
        "rate_duration": 0.,
        "rate_energy_range": [200, 5000],
        "classification": {
            "GRB": 0.,
            "SGR": 0.,
            "Solar": 0.,
            "Local Particles": 0.
        },
        "prob_short": 0.,
        "gct_snr": 0.,
        "detector_status": {
            "ACS0": "triggered",
            "ACS1": "triggered",
            "ACS2": "triggered",
            "ACS3": "triggered",
            "ACS4": "triggered",
            "ACS5": "triggered"
        },
        "t90": 0.,
        "t90_error": [0.],
        "t50": 0.,
        "t50_error": [0.],
        "best_fit_model": "Band",
        "band": {
            "amplitude": 0.,
            "amplitude_error": 0.,
            "pivot_energy": 0.,
            "alpha": 0.,
            "alpha_error": 0.,
            "beta": 0.,
            "beta_error": 0.,
            "epeak": 0.,
            "epeak_error": 0.
        },
        "flux": 0.,
        "flux_error": 0.,
        "flux_unit": "erg/cm2/s",
        "flux_spectral_band": [200, 5000],
        "fluence": 0.,
        "fluence_error": 0.,
        "fluence_spectral_band": [200, 5000],
        "fluence_time_range": [0., 0.],
        "polarization_candidate": False
    }
    return notice_data
