# PQ Readiness Radar · Español

**Revela una clave pública. Descubre qué registros de Bitcoin quedarían vinculados.**

La versión experimental **0.3.0** añade **Bitcoin Key-Reveal Lab**. Compara el inventario con una suposición de revelación, sin convertir esa suposición en un hecho. El ejemplo pasa de cero a dos vínculos nuevos con los bytes exactos y a tres al incluir la otra codificación del mismo punto. Cada coincidencia explica su origen.

[**Abrir el laboratorio →**](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/key-reveal-lab.html) · [Modelo y reproducción](key-reveal.md)

Conserva los otros dos modos. `scan` localiza candidatos de llamadas a APIs criptográficas en Python y JavaScript/TypeScript. `bitcoin` inspecciona un archivo local compatible con `listunspent` de Bitcoin Core. Ambos funcionan sin conexión y producen informes que explican la evidencia y sus límites.

[**Demo de Bitcoin →**](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/bitcoin-demo.html) · [Demo de código fuente](https://andrsbv.github.io/andrsbv/projects/pq-readiness-radar/docs/demo-report.html)

## Probar con datos sintéticos

Desde esta carpeta, con Python 3.11 o posterior:

```bash
python -m pqradar bitcoin-scenario examples/key-reveal/inventory.json --public-keys examples/key-reveal/public-keys.json --include-equivalent-encodings --format html --output escenario.html
python -m pqradar scan examples/demo-project --format html --output codigo-report.html
python -m pqradar bitcoin examples/bitcoin/demo-utxos.json --format html --output bitcoin-report.html
```

Abre los HTML en tu navegador. La demo de Bitcoin contiene una plantilla sin soporte a propósito: genera el informe y termina con código `2` para señalar cobertura incompleta. Los [resultados esperados](../examples/bitcoin/README.md) permiten reproducir la revisión.

No requiere cuentas, claves API ni instalar las dependencias del código analizado. No ejecuta ese código ni se conecta a un nodo.

## Qué distingue el análisis de Bitcoin

| Evidencia | Interpretación |
| --- | --- |
| Clave visible | Una plantilla reconocida contiene una clave pública válida como punto de curva. No demuestra un ataque práctico. |
| Clave enlazada | El hash de una salida coincide exactamente con una clave SEC visible en otra salida del archivo. El informe enlaza ambos registros. |
| Solo hash en este inventario | No hubo coincidencia en el índice compatible. El historial podría haber revelado la clave. |
| Política de script pendiente | P2SH/P2WSH requiere más contexto. Un script local puede verificarse contra su hash sin demostrar que fue publicado. |
| Sin soporte o inválido | La cobertura tiene un límite visible; no se interpreta como seguridad. |

El informe omite direcciones, identificadores de transacción, montos, scripts y claves. Conserva índices y relaciones: **no garantiza anonimato**. Mantén privado el archivo original y nunca entregues semillas, claves privadas ni respaldos de billeteras. El campo `safe` de Bitcoin Core no es un veredicto de seguridad cuántica; `reused` se muestra como un dato del archivo, no como historial verificado.

## Mejoras del análisis de código

Python ahora distingue ámbitos léxicos y descarta candidatos con parámetros que ocultan imports, reasignaciones, imports condicionales u otros enlaces ambiguos. Es una decisión conservadora: reduce falsos positivos conocidos, pero también puede omitir llamadas reales. JavaScript/TypeScript sigue usando un tokenizador limitado.

Las once reglas separan candidatos de migración RSA/ECC/DH, revisión de contexto AES/hashes e integración de APIs poscuánticas. No basta con encontrar un nombre como ML-KEM para certificar un sistema. El modo de código permite JSON, HTML, texto y SARIF; el de Bitcoin permite JSON, HTML y texto.

El nuevo comando `bitcoin-scenario` tiene un gate opcional `--fail-on-new-link`: devuelve `1` si encuentra vínculos condicionales nuevos. La cobertura incompleta conserva prioridad y devuelve `2`. Los informes omiten las claves originales y los identificadores de billetera. El laboratorio calcula las coincidencias en el navegador. En **Edit inputs** puedes probar una clave SEC pública y hasta 64 scripts de salida públicos, uno por línea. **Calculate links** actualiza el gráfico. Selecciona una salida para comparar los hashes. La exportación JSON omite los scripts, las claves y los hashes. Usa la CLI para inventarios completos y varias claves.

## Límites y colaboración

**No es un certificado “quantum-proof”.** No consulta historial, valida propiedad, calcula fondos en riesgo ni recomienda transferencias. Ninguna categoría demuestra seguridad o compromiso de una billetera. El análisis de código tampoco cubre dependencias transitivas, certificados, tráfico o infraestructura.

La suite tiene 146 pruebas y una configuración CI para Python 3.11–3.14; el [registro de verificación](verification.md) distingue las comprobaciones realizadas de las garantías que no ofrece. Consulta el [modelo de Bitcoin](bitcoin-exposure.md), los [límites del detector](detection.md), el [contexto poscuántico](bitcoin-and-pqc.md) y [cómo contribuir](../CONTRIBUTING.md). Los ejemplos sintéticos que reproduzcan errores son especialmente útiles.
