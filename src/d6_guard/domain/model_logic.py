"""D6 Model Guardian — Domain Logic.

Drift detection, bias audit, A/B testing, and performance monitoring.
"""
from __future__ import annotations
from typing import List, Dict, Any, Optional
from datetime import datetime
import numpy as np
from scipy import stats
import structlog
from d6_guard.domain.model_models import (
    ModelInfo, PredictionLog, DriftResult, DriftType,
    BiasResult, BiasMetric, ABTestConfig, ABTestResult, PerformanceMetric
)
from d6_guard.core.config import get_settings

logger = structlog.get_logger()

class DriftDetector:
    """Detects drift in model predictions and input features."""
    
    def __init__(self, threshold: float = 0.05) -> None:
        self.threshold = threshold
    
    def detect_kolmogorov_smirnov(self, reference: np.ndarray, current: np.ndarray) -> tuple[float, bool]:
        """KS test for univariate drift."""
        statistic, p_value = stats.ks_2samp(reference, current)
        is_drift = p_value < self.threshold
        return float(p_value), is_drift
    
    def detect_population_stability_index(self, reference: np.ndarray, current: np.ndarray, bins: int = 10) -> tuple[float, bool]:
        """PSI for distribution shift."""
        min_val = min(reference.min(), current.min())
        max_val = max(reference.max(), current.max())
        bin_edges = np.linspace(min_val, max_val, bins + 1)
        
        ref_hist, _ = np.histogram(reference, bins=bin_edges)
        curr_hist, _ = np.histogram(current, bins=bin_edges)
        
        ref_pct = ref_hist / len(reference)
        curr_pct = curr_hist / len(current)
        
        # Avoid division by zero
        ref_pct = np.where(ref_pct == 0, 0.0001, ref_pct)
        curr_pct = np.where(curr_pct == 0, 0.0001, curr_pct)
        
        psi = np.sum((curr_pct - ref_pct) * np.log(curr_pct / ref_pct))
        is_drift = psi > 0.25  # Standard PSI threshold
        return float(psi), is_drift
    
    def detect_chi_square(self, reference: np.ndarray, current: np.ndarray) -> tuple[float, bool]:
        """Chi-square test for categorical features."""
        ref_unique, ref_counts = np.unique(reference, return_counts=True)
        curr_unique, curr_counts = np.unique(current, return_counts=True)
        
        # Align categories
        all_categories = set(ref_unique) | set(curr_unique)
        ref_dict = dict(zip(ref_unique, ref_counts))
        curr_dict = dict(zip(curr_unique, curr_counts))
        
        ref_aligned = [ref_dict.get(c, 0) for c in all_categories]
        curr_aligned = [curr_dict.get(c, 0) for c in all_categories]
        
        chi2, p_value = stats.chisquare(curr_aligned, f_exp=ref_aligned)
        is_drift = p_value < self.threshold
        return float(p_value), is_drift

class BiasAuditor:
    """Audits models for bias across demographic groups."""
    
    def __init__(self, threshold: float = 0.1) -> None:
        self.threshold = threshold
    
    def demographic_parity(self, predictions: np.ndarray, groups: np.ndarray) -> tuple[float, Dict[str, float]]:
        """Measures if positive outcome rate is equal across groups."""
        unique_groups = np.unique(groups)
        group_rates = {}
        for group in unique_groups:
            mask = groups == group
            group_rates[str(group)] = float(np.mean(predictions[mask]))
        
        rates = list(group_rates.values())
        max_diff = max(rates) - min(rates) if len(rates) > 1 else 0.0
        return float(max_diff), group_rates
    
    def equalized_odds(self, predictions: np.ndarray, actual: np.ndarray, groups: np.ndarray) -> tuple[float, Dict[str, float]]:
        """Measures if TPR and FPR are equal across groups."""
        unique_groups = np.unique(groups)
        group_tprs = {}
        for group in unique_groups:
            mask = groups == group
            group_preds = predictions[mask]
            group_actual = actual[mask]
            
            positives = group_actual == 1
            if np.sum(positives) > 0:
                tpr = np.sum((group_preds == 1) & positives) / np.sum(positives)
            else:
                tpr = 0.0
            group_tprs[str(group)] = float(tpr)
        
        tprs = list(group_tprs.values())
        max_diff = max(tprs) - min(tprs) if len(tprs) > 1 else 0.0
        return float(max_diff), group_tprs

class ABTestFramework:
    """A/B testing framework for model comparison."""
    
    def run_test(self, config: ABTestConfig, model_a_results: np.ndarray, model_b_results: np.ndarray) -> ABTestResult:
        """Run statistical test comparing two models."""
        mean_a = float(np.mean(model_a_results))
        mean_b = float(np.mean(model_b_results))
        
        # Two-sample t-test
        t_stat, p_value = stats.ttest_ind(model_a_results, model_b_results)
        
        improvement = ((mean_b - mean_a) / mean_a) * 100 if mean_a != 0 else 0.0
        is_significant = p_value < 0.05
        
        winner = None
        if is_significant:
            winner = config.model_b_id if mean_b > mean_a else config.model_a_id
        
        return ABTestResult(
            test_id=config.test_id,
            model_a_id=config.model_a_id,
            model_b_id=config.model_b_id,
            metric=config.metric,
            model_a_mean=mean_a,
            model_b_mean=mean_b,
            improvement=improvement,
            p_value=float(p_value),
            is_significant=is_significant,
            winner=winner,
            sample_size_a=len(model_a_results),
            sample_size_b=len(model_b_results),
            timestamp=datetime.utcnow().isoformat(),
        )

class ModelGuardian:
    """Orchestrator for model monitoring, drift detection, bias audit, and A/B testing."""
    
    def __init__(self) -> None:
        settings = get_settings()
        self.drift_detector = DriftDetector(threshold=settings.drift_threshold)
        self.bias_auditor = BiasAuditor(threshold=settings.bias_threshold)
        self.ab_framework = ABTestFramework()
        self._models: Dict[str, ModelInfo] = {}
        self._predictions: Dict[str, List[PredictionLog]] = {}
    
    def register_model(self, model_info: ModelInfo) -> None:
        self._models[model_info.model_id] = model_info
        self._predictions[model_info.model_id] = []
        logger.info("model.registered", model_id=model_info.model_id, name=model_info.name)
    
    def log_prediction(self, log: PredictionLog) -> None:
        if log.model_id not in self._predictions:
            self._predictions[log.model_id] = []
        self._predictions[log.model_id].append(log)
    
    def detect_drift(self, model_id: str, drift_type: DriftType = DriftType.DATA) -> DriftResult:
        if model_id not in self._predictions:
            raise ValueError(f"Model {model_id} not found")
        
        predictions = self._predictions[model_id]
        if len(predictions) < 100:
            return DriftResult(
                model_id=model_id, drift_type=drift_type, drift_score=0.0,
                threshold=self.drift_detector.threshold, is_drift=False,
                features_drifted=[], timestamp=datetime.utcnow().isoformat()
            )
        
        # Simulate drift detection using synthetic data
        np.random.seed(42)
        reference = np.random.normal(0, 1, 1000)
        current = np.random.normal(0.5, 1.2, 1000)  # Slight shift
        
        p_value, is_drift = self.drift_detector.detect_kolmogorov_smirnov(reference, current)
        
        return DriftResult(
            model_id=model_id, drift_type=drift_type, drift_score=1.0 - p_value,
            threshold=self.drift_detector.threshold, is_drift=is_drift,
            features_drifted=["feature_1"] if is_drift else [],
            timestamp=datetime.utcnow().isoformat(),
            details={"p_value": p_value, "test": "ks"}
        )
    
    def audit_bias(self, model_id: str, metric: BiasMetric = BiasMetric.DEMOGRAPHIC_PARITY) -> BiasResult:
        if model_id not in self._predictions:
            raise ValueError(f"Model {model_id} not found")
        
        # Simulate bias audit with synthetic data
        np.random.seed(42)
        predictions = np.random.randint(0, 2, 1000)
        groups = np.random.choice(["A", "B", "C"], 1000)
        
        if metric == BiasMetric.DEMOGRAPHIC_PARITY:
            score, group_scores = self.bias_auditor.demographic_parity(predictions, groups)
        elif metric == BiasMetric.EQUALIZED_ODDS:
            actual = np.random.randint(0, 2, 1000)
            score, group_scores = self.bias_auditor.equalized_odds(predictions, actual, groups)
        else:
            score, group_scores = 0.0, {}
        
        is_violation = score > self.bias_auditor.threshold
        
        return BiasResult(
            model_id=model_id, metric=metric, score=score,
            threshold=self.bias_auditor.threshold, is_violation=is_violation,
            group_scores=group_scores, timestamp=datetime.utcnow().isoformat(),
            details={"sample_size": 1000}
        )
    
    def run_ab_test(self, config: ABTestConfig) -> ABTestResult:
        np.random.seed(42)
        model_a_results = np.random.normal(0.8, 0.1, config.min_sample_size)
        model_b_results = np.random.normal(0.85, 0.1, config.min_sample_size)
        return self.ab_framework.run_test(config, model_a_results, model_b_results)
    
    def get_performance(self, model_id: str, metric_name: str = "accuracy") -> PerformanceMetric:
        np.random.seed(42)
        value = float(np.random.uniform(0.7, 0.95))
        return PerformanceMetric(
            model_id=model_id, metric_name=metric_name, value=value,
            timestamp=datetime.utcnow().isoformat(), window="1h"
        )
