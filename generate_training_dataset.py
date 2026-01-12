import os
import json
import numpy as np
import pandas as pd
import random
import multiprocessing
import time
from pathlib import Path


REAL_DATA_PATH = Path("../Sensore/CAMPIONI_ACQUISITI") 
OUTPUT_FILE = "dataset_addestramento_reale_aug.csv"
SAMPLES_PER_CLASS_TARGET = 5000 

CLASSES = ['VERY_POSITIVE', 'POSITIVE', 'MEDIUM', 'NEGATIVE', 'VERY_NEGATIVE']

# --- FATTORI DI CONVERSIONE (DA DATASHEET / JSON) ---
# Acc: 0.488 mg/LSB -> 0.000488 g/LSB
SENSITIVITY_ACC = 0.000488 
# Gyro: 4 LSB = 0.56 dps -> 0.14 dps/LSB
SENSITIVITY_GYRO = 0.140   
# Mag:  1.5 mG/LSB -> 0.0015 G/LSB
SENSITIVITY_MAG = 0.0015   

# Profili temperatura (
TEMP_PROFILES = {
    'VERY_POSITIVE': {'stability': 1.0, 'base_range': (-20, 50)},
    'POSITIVE':      {'stability': 2.5, 'base_range': (-20, 50)},
    'MEDIUM':        {'stability': 5.0, 'base_range': (-20, 50)},
    'NEGATIVE':      {'stability': 10.0,'base_range': (-20, 50)},
    'VERY_NEGATIVE': {'stability': 25.0,'base_range': (-20, 50)}
}

def load_real_samples(base_path):
    samples_db = {c: [] for c in CLASSES}
    
    if not base_path.exists():
        print(f"[WARN] Path {base_path} non trovato. Provo ./CAMPIONI_ACQUISITI")
        base_path = Path("./CAMPIONI_ACQUISITI")

    for label in CLASSES:
        class_path = base_path / label
        if not class_path.exists(): continue
            
        acq_folders = [f for f in class_path.iterdir() if f.is_dir()]
        print(f"[INFO] Caricamento {label}: trovati {len(acq_folders)} campioni.")
        
        for folder in acq_folders:
            try:
                with open(folder / "lsm6dsv16x_acc.json") as f: acc_raw = json.load(f)
                with open(folder / "lsm6dsv16x_gyro.json") as f: gyro_raw = json.load(f)
                with open(folder / "lis2mdl_mag.json") as f: mag_raw = json.load(f)
                with open(folder / "lps22df_press.json") as f: press_raw = json.load(f)
                
                # --- CONVERSIONE  RAW -> FISICO ---
                acc_np = np.array([[x['x'], x['y'], x['z']] for x in acc_raw]) * SENSITIVITY_ACC
                gyro_np = np.array([[x['x'], x['y'], x['z']] for x in gyro_raw]) * SENSITIVITY_GYRO
                mag_np = np.array([[x['x'], x['y'], x['z']] for x in mag_raw]) * SENSITIVITY_MAG
                press_np = np.array([x['value'] for x in press_raw])

                sample = {'acc': acc_np, 'gyro': gyro_np, 'mag': mag_np, 'press': press_np}
                samples_db[label].append(sample)
            except Exception as e:
                print(f"[ERR] Errore {folder}: {e}")
                
    return samples_db

def calculate_stats(signal):
    if len(signal) == 0: return {'mean':0, 'std':0, 'min':0, 'max':0, 'rms':0}
    return {
        'mean': np.mean(signal),
        'std': np.std(signal),
        'min': np.min(signal),
        'max': np.max(signal),
        'rms': np.sqrt(np.mean(signal**2))
    }

def augment_signal(signal_matrix, intensity=0.05):
    rng = np.random.default_rng()
    # Roll
    shift = rng.integers(0, len(signal_matrix))
    aug_signal = np.roll(signal_matrix, shift, axis=0)
    # Scale
    scale_factor = rng.uniform(1.0 - intensity, 1.0 + intensity)
    aug_signal = aug_signal * scale_factor
    # Noise 
    noise_mag = np.std(aug_signal) * 0.1 
    if noise_mag == 0: noise_mag = 0.001 
    noise = rng.normal(0, noise_mag, aug_signal.shape)
    aug_signal += noise
    return aug_signal

def generate_synthetic_temp_features(label):
    rng = np.random.default_rng()
    profile = TEMP_PROFILES[label]
    stability = profile['stability']
    base_temp = rng.uniform(*profile['base_range'])
    
    is_start = rng.random() < 0.2
    
    if is_start:
        history_std = 0.0
        curr_temp = base_temp + ((stability + rng.uniform(2, 10)) * rng.choice([-1, 1]) if label in ['NEGATIVE', 'VERY_NEGATIVE'] else 0)
        hist_mean = base_temp
        hist_min = hist_mean
        hist_max = hist_mean
    else:
        if label in ['VERY_POSITIVE', 'POSITIVE', 'MEDIUM']:
            curr_temp = base_temp + rng.uniform(-stability, stability)
            hist_mean = curr_temp + rng.uniform(-0.5, 0.5)
            history_std = rng.uniform(0.01, 1.0)
        else:
            hist_mean = base_temp
            history_std = rng.uniform(0.5, 2.0)
            curr_temp = base_temp + (stability + rng.uniform(3, 15)) * rng.choice([-1, 1])
            
        hist_min = hist_mean - (history_std * 3)
        hist_max = hist_mean + (history_std * 3)
        
    return {
        'temp_current': curr_temp, 'temp_history_mean': hist_mean, 'temp_history_std': history_std,
        'temp_history_min': hist_min, 'temp_history_max': hist_max
    }

def worker_generate_batch(label, n_samples, real_samples_list):
    if not real_samples_list: return []
    batch_data = []
    for _ in range(n_samples):
        seed_sample = random.choice(real_samples_list)
        row = {'label': label}
        
        # Augmentation
        aug_acc = augment_signal(seed_sample['acc'])
        for i, ax in enumerate(['x', 'y', 'z']):
            stats = calculate_stats(aug_acc[:, i])
            for k, v in stats.items(): row[f'acc_{ax}_{k}'] = v
            
        aug_gyro = augment_signal(seed_sample['gyro'])
        for i, ax in enumerate(['x', 'y', 'z']):
            stats = calculate_stats(aug_gyro[:, i])
            for k, v in stats.items(): row[f'gyro_{ax}_{k}'] = v
            
        aug_mag = augment_signal(seed_sample['mag'])
        for i, ax in enumerate(['x', 'y', 'z']):
            stats = calculate_stats(aug_mag[:, i])
            for k, v in stats.items(): row[f'mag_{ax}_{k}'] = v
        
        # Press & Temp
        aug_press = augment_signal(seed_sample['press'].reshape(-1, 1)).flatten()
        p_stats = calculate_stats(aug_press)
        row['press_mean'] = p_stats['mean']
        row['press_std'] = p_stats['std']
        
        row.update(generate_synthetic_temp_features(label))
        batch_data.append(row)
    return batch_data

def main():
    print(f"[INFO] Inizio generazione (CONVERSIONE UNITA' FISICHE) da: {REAL_DATA_PATH}")
    real_samples_db = load_real_samples(REAL_DATA_PATH)
    
    if sum(len(v) for v in real_samples_db.values()) == 0:
        print("[ERR] Nessun dato reale trovato!")
        return

    num_cores = multiprocessing.cpu_count()
    chunk_size = SAMPLES_PER_CLASS_TARGET // num_cores
    remainder = SAMPLES_PER_CLASS_TARGET % num_cores
    
    tasks = []
    for label in CLASSES:
        if not real_samples_db[label]: continue
        for i in range(num_cores):
            n = chunk_size + (remainder if i == num_cores - 1 else 0)
            if n > 0: tasks.append((label, n, real_samples_db[label]))

    with multiprocessing.Pool(processes=num_cores) as pool:
        results = pool.starmap(worker_generate_batch, tasks)

    flat_results = [item for sublist in results for item in sublist]
    df = pd.DataFrame(flat_results)
    df = df.sample(frac=1).reset_index(drop=True)
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"[SUCCESS] Dataset generato con SCALING CORRETTO: {OUTPUT_FILE}")

if __name__ == "__main__":
    main()