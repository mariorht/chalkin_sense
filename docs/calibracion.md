# Calibración

El firmware guarda los parámetros de calibración en la **NVS** (Non-Volatile Storage) del ESP32, en el namespace `chalkin`.

## Proceso

### 1. Tara (zero)

Con la célula colgada y **sin carga**, registrar el valor crudo del ADC:

```
adc_zero = valor_leido_sin_carga
```

### 2. Factor de escala

Colgar una masa conocida (recomendable 20 kg verificados en báscula) y registrar el valor del ADC:

```
adc_val = valor_leido_con_masa

factor = (adc_val - adc_zero) / 20.0     # en raw por kg
```

### 3. Fuerza en kg a partir de un valor crudo

```
kg = (adc_raw - adc_zero) / factor
```

### 4. Persistencia

Guardar `adc_zero` y `factor` en NVS. Claves:

| Clave | Tipo | Descripción |
| :--- | :--- | :--- |
| `adc_zero` | float | Valor ADC sin carga |
| `adc_scale` | float | Factor de escala (raw por kg) |

Definidas en `firmware/include/config.h` (`NVS_NAMESPACE`, `NVS_KEY_ZERO`, `NVS_KEY_SCALE`).

> Se recomienda recalibrar periódicamente, ya que la célula y el sistema pueden sufrir deriva con la temperatura y el uso.
