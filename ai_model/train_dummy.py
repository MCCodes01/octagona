import pandas as pd
import numpy as np
import xgboost as xgb
import pickle
import json
import os
from datetime import datetime

def train_dummy():
    print("Training dummy model...")
    
    feature_names = [
        'f1_total_fights', 'f1_avg_sig_strikes', 'f1_striking_accuracy',
        'f1_avg_takedowns', 'f1_takedown_accuracy', 'f1_avg_knockdowns',
        'f1_avg_sub_attempts', 'f1_height_inches', 'f1_weight_lbs', 'f1_reach_inches', 'f1_age',
        'f2_total_fights', 'f2_avg_sig_strikes', 'f2_striking_accuracy',
        'f2_avg_takedowns', 'f2_takedown_accuracy', 'f2_avg_knockdowns',
        'f2_avg_sub_attempts', 'f2_height_inches', 'f2_weight_lbs', 'f2_reach_inches', 'f2_age',
        'experience_diff', 'striking_acc_diff', 'takedown_acc_diff',
        'height_diff', 'reach_diff', 'age_diff'
    ]
    
    # Generate synthetic data
    n_samples = 1000
    X = np.random.rand(n_samples, len(feature_names))
    
    # Create a DataFrame to easily manipulate columns
    df = pd.DataFrame(X, columns=feature_names)
    
    # Make some features meaningful
    # Experience diff: range -20 to 20
    df['experience_diff'] = np.random.uniform(-20, 20, n_samples)
    
    # Age diff: range -10 to 10
    df['age_diff'] = np.random.uniform(-10, 10, n_samples)
    
    # Target logic: Win if more experienced and younger (with LOTS of noise)
    # Score = experience_diff * 0.3 - age_diff * 0.3 + noise
    # Increased noise std from 5 to 15 to make it harder/less confident
    score = df['experience_diff'] * 0.3 - df['age_diff'] * 0.3 + np.random.normal(0, 15, n_samples)
    y = (score > 0).astype(int)
    
    X = df.values
    
    # Use a simpler model to prevent overfitting and get softer probabilities
    model = xgb.XGBClassifier(
        use_label_encoder=False, 
        eval_metric='logloss',
        max_depth=2,          # Shallow trees
        n_estimators=20,      # Fewer trees
        learning_rate=0.1     # Slower learning
    )
    model.fit(X, y)
    
    # Save model
    output_dir = '/models'
    os.makedirs(output_dir, exist_ok=True)
    
    version = f"v{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    model_path = os.path.join(output_dir, f'ufc_predictor_{version}.pkl')
    
    # We need to match the structure expected by prediction_api.py
    # It expects: {'model': model, 'feature_names': feature_names, 'version': version}
    # And prediction_api.py uses feature_engineer.feature_names? 
    # No, it loads feature_names from pickle.
    # But feature_engineer produces specific features.
    # If the model expects 'feature_0' but feature_engineer produces 'height_diff', it will mismatch.
    # However, prediction_api.py does:
    # X = pd.DataFrame([features])[feature_names].fillna(0)
    # If feature_names from pickle don't match features from engineer, it will fill with 0.
    # This is fine for a dummy model.
    
    with open(model_path, 'wb') as f:
        pickle.dump({
            'model': model,
            'feature_names': feature_names,
            'version': version
        }, f)
        
    print(f"Saved dummy model to {model_path}")

if __name__ == "__main__":
    train_dummy()
