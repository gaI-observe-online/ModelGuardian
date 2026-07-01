# D6 Model Guardian — GAI-OBSERVE Model Monitoring Service

**Persona:** D6 Model Guardian  
**Tier:** Domain Specialist  
**Role:** Drift detection, bias audit, and model monitoring  
**Version:** 1.0.0  
**License:** MIT

---

## Overview

The D6 Model Guardian monitors AI models for drift, bias, and performance degradation. It provides:

- **Drift Detection**: KS test, PSI, chi-square for data/concept/feature drift
- **Bias Audit**: Demographic parity, equalized odds, equal opportunity, calibration
- **A/B Testing**: Statistical comparison of model variants
- **Performance Monitoring**: Accuracy, latency, throughput tracking

---

## Quick Start

```bash
# Local development
docker compose up -d

# Check health
curl http://localhost:8000/health

# Register a model
curl -X POST http://localhost:8000/api/v1/models/register \
  -H "Content-Type: application/json" \
  -d '{"model_id": "model-001", "name": "Test Model", "version": "1.0.0", "model_type": "classification"}'

# Detect drift
curl -X POST http://localhost:8000/api/v1/drift/detect \
  -H "Content-Type: application/json" \
  -d '{"model_id": "model-001", "drift_type": "data"}'

# Audit bias
curl -X POST http://localhost:8000/api/v1/bias/audit \
  -H "Content-Type: application/json" \
  -d '{"model_id": "model-001", "metric": "demographic_parity"}'
```

---

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Liveness probe |
| `/ready` | GET | Readiness probe |
| `/metrics` | GET | Prometheus metrics |
| `/api/v1/models/register` | POST | Register model |
| `/api/v1/models` | GET | List models |
| `/api/v1/drift/detect` | POST | Detect drift |
| `/api/v1/bias/audit` | POST | Audit bias |
| `/api/v1/ab/test` | POST | Run A/B test |
| `/api/v1/performance/{model_id}` | GET | Get performance metrics |

---

## Metrics

- `d6_guard_request_latency_seconds` — Request latency
- `d6_guard_prediction_latency_seconds` — Prediction latency
- `d6_guard_drift_detected_total` — Drift detection events
- `d6_guard_bias_violations_total` — Bias violations
- `d6_guard_model_performance` — Model performance score
- `d6_guard_ab_test_results_total` — A/B test results
- `d6_guard_active_models` — Active models count

---

## License

MIT License — see LICENSE for details.
