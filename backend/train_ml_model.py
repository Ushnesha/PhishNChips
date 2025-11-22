#!/usr/bin/env python3
"""
Train TensorFlow/Keras Neural Network for Phishing Risk Scoring
"""
import numpy as np
import json
from pathlib import Path
from typing import List, Dict
import tensorflow as tf
from tensorflow import keras
from tensorflow.keras import layers
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import feature extraction from main module
import sys
sys.path.insert(0, str(Path(__file__).parent))
from main_cloud_ready import extract_url_features, _get_feature_vector


def load_training_data(data_file: str) -> tuple:
    """
    Load training data from JSON file
    Expected format: [{"url": "...", "is_phishing": 1 or 0}, ...]
    """
    with open(data_file, 'r') as f:
        data = json.load(f)
    
    X = []  # Features
    y = []  # Labels (1 = phishing, 0 = legitimate)
    
    for item in data:
        url = item['url']
        label = item.get('is_phishing', item.get('risk_score', 0.0))
        
        # Convert risk_score to binary label if needed
        if isinstance(label, float):
            label = 1 if label >= 0.7 else 0
        
        # Extract features
        features = extract_url_features(url)
        feature_vector = _get_feature_vector(features)
        
        X.append(feature_vector)
        y.append(label)
    
    return np.array(X), np.array(y)


def create_model(input_dim: int = 27) -> keras.Model:
    """
    Create neural network model architecture
    """
    model = keras.Sequential([
        layers.Dense(64, activation='relu', input_shape=(input_dim,), name='dense_1'),
        layers.Dropout(0.3, name='dropout_1'),
        layers.Dense(32, activation='relu', name='dense_2'),
        layers.Dropout(0.2, name='dropout_2'),
        layers.Dense(16, activation='relu', name='dense_3'),
        layers.Dense(1, activation='sigmoid', name='output')
    ])
    
    model.compile(
        optimizer=keras.optimizers.Adam(learning_rate=0.001),
        loss='binary_crossentropy',
        metrics=['accuracy']  # Simplified: only accuracy metric
    )
    
    return model


def train_model(X_train, y_train, X_val, y_val, epochs: int = 50, batch_size: int = 32):
    """
    Train the neural network model
    """
    logger.info(f"Training model on {len(X_train)} samples")
    logger.info(f"Validation set: {len(X_val)} samples")
    
    # Create model
    model = create_model(input_dim=X_train.shape[1])
    
    # Print model summary
    model.summary()
    
    # Callbacks
    callbacks = [
        keras.callbacks.EarlyStopping(
            monitor='val_loss',
            patience=10,
            restore_best_weights=True
        ),
        keras.callbacks.ModelCheckpoint(
            'models/phishing_nn_model.h5',
            monitor='val_loss',
            save_best_only=True,
            verbose=1
        ),
        keras.callbacks.ReduceLROnPlateau(
            monitor='val_loss',
            factor=0.5,
            patience=5,
            min_lr=0.0001
        )
    ]
    
    # Train model
    history = model.fit(
        X_train, y_train,
        validation_data=(X_val, y_val),
        epochs=epochs,
        batch_size=batch_size,
        callbacks=callbacks,
        verbose=1
    )
    
    # Evaluate
    train_results = model.evaluate(X_train, y_train, verbose=0)
    val_results = model.evaluate(X_val, y_val, verbose=0)
    
    train_loss, train_acc = train_results[0], train_results[1]
    val_loss, val_acc = val_results[0], val_results[1]
    
    logger.info(f"\nTraining Loss: {train_loss:.4f}, Accuracy: {train_acc:.4f}")
    logger.info(f"Validation Loss: {val_loss:.4f}, Accuracy: {val_acc:.4f}")
    
    return model, history


def generate_synthetic_training_data(output_file: str, num_samples: int = 10000):
    """
    Generate synthetic training data for demonstration
    In production, use real labeled phishing data
    """
    from main_cloud_ready import extract_url_features, _get_feature_vector
    import random
    
    # Phishing URL patterns
    phishing_patterns = [
        'http://secure-login.tk/verify',
        'http://account-update.ml/login',
        'http://192.168.1.1/banking',
        'https://paypal-security.ga/confirm',
        'http://amazon-update.cf/urgent',
    ]
    
    # Legitimate URL patterns
    legitimate_patterns = [
        'https://google.com',
        'https://github.com',
        'https://stackoverflow.com',
        'https://amazon.com',
        'https://microsoft.com',
    ]
    
    data = []
    
    # Generate phishing samples
    for _ in range(num_samples // 2):
        url = random.choice(phishing_patterns)
        # Add variation
        if random.random() > 0.5:
            url = url.replace('.tk', random.choice(['.ml', '.ga', '.cf']))
        data.append({
            'url': url,
            'is_phishing': 1,
            'risk_score': random.uniform(0.7, 1.0)
        })
    
    # Generate legitimate samples
    for _ in range(num_samples // 2):
        url = random.choice(legitimate_patterns)
        data.append({
            'url': url,
            'is_phishing': 0,
            'risk_score': random.uniform(0.0, 0.3)
        })
    
    # Save to file
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)
    
    logger.info(f"Generated {len(data)} synthetic training samples to {output_file}")


def load_data_from_elasticsearch(size: int = 10000) -> tuple:
    """
    Load training data from Elasticsearch indices
    Uses existing phishing reports with risk_score as label
    """
    try:
        from config_cloud import es_config
        from elasticsearch import Elasticsearch
        
        # Get Elasticsearch client
        es_client = Elasticsearch(**es_config.get_client_args())
        
        # Search across all regional indices
        indices = ['phish-us', 'phish-eu', 'phish-asia', 'phish-global']
        
        X = []
        y = []
        
        for index in indices:
            try:
                # Search for documents with risk_score
                # Elasticsearch 8.x uses query parameter directly
                response = es_client.search(
                    index=index,
                    size=size // len(indices),
                    query={"exists": {"field": "risk_score"}},
                    _source=["url", "risk_score"]
                )
                
                for hit in response['hits']['hits']:
                    doc = hit['_source']
                    url = doc.get('url')
                    risk_score = doc.get('risk_score', 0.0)
                    
                    if url:
                        # Convert risk_score to binary label
                        label = 1 if risk_score >= 0.7 else 0
                        
                        # Extract features
                        features = extract_url_features(url)
                        feature_vector = _get_feature_vector(features)
                        
                        X.append(feature_vector)
                        y.append(label)
                        
            except Exception as e:
                logger.warning(f"Could not load data from {index}: {e}")
                continue
        
        logger.info(f"Loaded {len(X)} samples from Elasticsearch")
        return np.array(X), np.array(y)
        
    except Exception as e:
        logger.error(f"Error loading data from Elasticsearch: {e}")
        return None, None


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Train TensorFlow/Keras model for phishing detection')
    parser.add_argument('--data', type=str, help='Training data JSON file')
    parser.add_argument('--generate-data', action='store_true', help='Generate synthetic training data')
    parser.add_argument('--from-es', action='store_true', help='Load training data from Elasticsearch')
    parser.add_argument('--samples', type=int, default=10000, help='Number of synthetic samples to generate or load from ES')
    parser.add_argument('--epochs', type=int, default=50, help='Number of training epochs')
    parser.add_argument('--batch-size', type=int, default=32, help='Batch size for training')
    
    args = parser.parse_args()
    
    # Create models directory
    models_dir = Path(__file__).parent / 'models'
    models_dir.mkdir(exist_ok=True)
    
    # Determine data source
    if args.from_es:
        # Load from Elasticsearch
        logger.info("Loading training data from Elasticsearch...")
        X, y = load_data_from_elasticsearch(size=args.samples)
        
        if X is None or len(X) == 0:
            logger.error("Failed to load data from Elasticsearch. Falling back to synthetic data.")
            data_file = 'training_data.json'
            generate_synthetic_training_data(data_file, args.samples)
            X, y = load_training_data(data_file)
        else:
            logger.info(f"Successfully loaded {len(X)} samples from Elasticsearch")
    
    elif args.generate_data:
        # Generate synthetic data
        data_file = 'training_data.json'
        generate_synthetic_training_data(data_file, args.samples)
        X, y = load_training_data(data_file)
    
    elif args.data:
        # Load from JSON file
        logger.info(f"Loading training data from {args.data}")
        X, y = load_training_data(args.data)
    
    else:
        logger.error("Please provide one of: --data <file>, --generate-data, or --from-es")
        return
    
    logger.info(f"Loaded {len(X)} samples")
    logger.info(f"Phishing samples: {np.sum(y)}, Legitimate samples: {len(y) - np.sum(y)}")
    
    # Split data
    X_train, X_val, y_train, y_val = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    
    # Normalize features (optional, but recommended)
    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_val = scaler.transform(X_val)
    
    # Save scaler for inference
    import pickle
    with open(models_dir / 'scaler.pkl', 'wb') as f:
        pickle.dump(scaler, f)
    
    # Train model
    model, history = train_model(
        X_train, y_train, X_val, y_val,
        epochs=args.epochs,
        batch_size=args.batch_size
    )
    
    # Save final model
    model_path = models_dir / 'phishing_nn_model.h5'
    model.save(model_path)
    logger.info(f"\n✅ Model saved to {model_path}")
    
    # Save model summary
    with open(models_dir / 'model_info.txt', 'w') as f:
        model.summary(print_fn=lambda x: f.write(x + '\n'))
    
    logger.info("\n✅ Training complete!")


if __name__ == '__main__':
    main()

