import json
import numpy as np
import os
import shutil
from pathlib import Path
import random


BASE_FOLDER = Path("./20251229_12_54_28") 
OUTPUT_BASE = Path("./test_scenarios")


SCENARIOS = {
    'POSITIVE': {
        # Target: ~0.25g rumore, 3.0 dps
        # Acc: 600 * 0.000488 = 0.29g 
        'acc_noise_add': 600,    
        'gyro_noise_add': 30,    
        'temp_drift': 3.0,      
        'shock_count': 0
    },
    'MEDIUM': {
        # Target: ~0.8g rumore, 12.0 dps
        # Acc: 1800 * 0.000488 = 0.87g 
        'acc_noise_add': 1800,   
        'gyro_noise_add': 100,    
        'temp_drift': 6.0,
        'shock_count': 1        
    },
    'NEGATIVE': {
        # Target: ~1.7g rumore, 35.0 dps
        # Acc: 3500 * 0.000488 = 1.7g
        'acc_noise_add': 3500,   
        'gyro_noise_add': 300,   
        'temp_drift': 12.0,
        'shock_count': 3
    },
    'VERY_NEGATIVE': {
        # Target: >4.0g rumore
        'acc_noise_add': 10000,   
        'gyro_noise_add': 1500,  
        'temp_drift': 30.0,     
        'shock_count': 5
    }
}

def load_json(path):
    with open(path, 'r') as f:
        return json.load(f)

def save_json(data, path):
    with open(path, 'w') as f:
        json.dump(data, f, separators=(',', ':')) 

def apply_noise_vector(data, key_x, key_y, key_z, noise_level):
    """Applica rumore gaussiano ai dati vettoriali."""
    new_data = []
    rng = np.random.default_rng()
    for sample in data:
        s = sample.copy()
        # Aggiunge rumore intero 
        noise = rng.normal(0, noise_level, 3).astype(int)
        s[key_x] += int(noise[0])
        s[key_y] += int(noise[1])
        s[key_z] += int(noise[2])
        new_data.append(s)
    return new_data

def apply_shocks(data, key_z, count, magnitude):
    """Inserisce picchi casuali  simulati."""
    if count <= 0: return data
    indices = np.random.choice(len(data), count, replace=False)
    for idx in indices:
        
        direction = 1 if random.random() > 0.5 else -1
        data[idx][key_z] += (magnitude * direction)
    return data

def apply_temp_drift(data, drift):
    """Applica drift lineare alla temperatura."""
    new_data = []
    for sample in data:
        s = sample.copy()
        # offset fisso per simulare il cambio di temperatura
        s['value'] += drift
        new_data.append(s)
    return new_data

def generate_scenario(name, params):
    print(f"[GEN] Generazione scenario: {name}...")
    target_dir = OUTPUT_BASE / name
    if target_dir.exists(): shutil.rmtree(target_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    # Copia file statici
    if (BASE_FOLDER / "acquisition_info.json").exists():
        shutil.copy(BASE_FOLDER / "acquisition_info.json", target_dir / "acquisition_info.json")
    
    #  Modifica Accelerometro
    if (BASE_FOLDER / "lsm6dsv16x_acc.json").exists():
        acc_data = load_json(BASE_FOLDER / "lsm6dsv16x_acc.json")
        acc_data = apply_noise_vector(acc_data, 'x', 'y', 'z', params['acc_noise_add'])
        acc_data = apply_shocks(acc_data, 'z', params['shock_count'], 16000) # 16000 LSB ~ 8g shock
        save_json(acc_data, target_dir / "lsm6dsv16x_acc.json")

    #  Modifica Giroscopio
    if (BASE_FOLDER / "lsm6dsv16x_gyro.json").exists():
        gyro_data = load_json(BASE_FOLDER / "lsm6dsv16x_gyro.json")
        gyro_data = apply_noise_vector(gyro_data, 'x', 'y', 'z', params['gyro_noise_add'])
        save_json(gyro_data, target_dir / "lsm6dsv16x_gyro.json")

    #  Modifica Magnetometro 
    if (BASE_FOLDER / "lis2mdl_mag.json").exists():
        mag_data = load_json(BASE_FOLDER / "lis2mdl_mag.json")
        mag_data = apply_noise_vector(mag_data, 'x', 'y', 'z', 50) 
        save_json(mag_data, target_dir / "lis2mdl_mag.json")

    # Modifica Temperatura
    if (BASE_FOLDER / "stts22h_temp.json").exists():
        temp_data = load_json(BASE_FOLDER / "stts22h_temp.json")
        temp_data = apply_temp_drift(temp_data, params['temp_drift'])
        save_json(temp_data, target_dir / "stts22h_temp.json")

    # Pressione
    if (BASE_FOLDER / "lps22df_press.json").exists():
        shutil.copy(BASE_FOLDER / "lps22df_press.json", target_dir / "lps22df_press.json")

    print(f"   -> Salvato in {target_dir}")

def main():
    if not BASE_FOLDER.exists():
        print(f"[ERR] Cartella base {BASE_FOLDER} non trovata.")
        return

    # Genera cartella VERY_POSITIVE 
    vp_dir = OUTPUT_BASE / "VERY_POSITIVE"
    if vp_dir.exists(): shutil.rmtree(vp_dir)
    shutil.copytree(BASE_FOLDER, vp_dir)
    print(f"[GEN] Generazione scenario: VERY_POSITIVE (Copia originale)")

    # Genera gli altri scenari
    for name, params in SCENARIOS.items():
        generate_scenario(name, params)

    print("\n[SUCCESS] Tutti gli scenari generati in ./test_scenarios/")

if __name__ == "__main__":
    main()