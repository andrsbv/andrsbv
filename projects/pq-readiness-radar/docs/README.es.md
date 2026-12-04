# PQ Readiness Radar · Español

**Un inventario para empezar a planificar tu transición poscuántica.**

La herramienta revisa código Python y JavaScript/TypeScript, localiza llamadas a APIs criptográficas conocidas y genera un informe visual. Sirve para que desarrolladores y equipos de seguridad tengan una lista concreta que revisar con los responsables de cada sistema.

## Probar

Desde la carpeta del repositorio, con Python 3.11 o posterior:

```bash
python -m pqradar scan examples/demo-project --format html --output report.html
```

Abre `report.html`. Puedes buscar por archivo o algoritmo, filtrar por categoría y consultar evidencia, recomendaciones y fuentes. Los archivos de ejemplo son ficticios y no se ejecutan.

Para revisar tu proyecto:

```bash
python -m pqradar scan ../mi-proyecto --format json --output inventario.json
```

No requiere cuentas, claves API ni instalar las dependencias del proyecto analizado. Los resultados JSON y SARIF facilitan su integración en otras herramientas.

## Cómo interpretar los resultados

| Categoría | Significado |
| --- | --- |
| Planificar transición | Se encontró un candidato de uso de RSA, curvas elípticas o DH. Confirma el protocolo y el uso de la clave. |
| Revisar contexto | AES y hashes requieren un análisis diferente. Su presencia no equivale a una vulnerabilidad cuántica. |
| Verificar integración PQC | Aparece el nombre de una API poscuántica. Eso no certifica su implementación ni el sistema completo. |

El programa distingue firmas de intercambio de claves cuando la API lo permite. Si no puede inferir la finalidad, lo indica. Una migración requiere verificar bibliotecas, protocolos, compatibilidad, almacenamiento de claves y rendimiento.

**No es un certificado “quantum-proof”.** No ejecuta ataques, no cambia claves, no accede a billeteras y no mueve bitcoin. Tampoco promete la fecha de llegada de una computadora cuántica capaz de romper criptografía real.

Su cobertura actual es limitada: código fuente compatible, APIs incluidas en el registro, sin análisis de dependencias transitivas, certificados, tráfico ni infraestructura. Revisa [los límites](detection.md), [el contexto de Bitcoin](bitcoin-and-pqc.md) y [cómo contribuir](../CONTRIBUTING.md).

