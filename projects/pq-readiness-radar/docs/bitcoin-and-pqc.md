# Bitcoin, seguridad cuántica y el alcance del proyecto

Revisión de fuentes: **6 de diciembre de 2026**. Este documento es contexto técnico, no una recomendación de inversión ni una guía para mover fondos.

## Firmas, hashes y acuerdos de claves son problemas distintos

Bitcoin utiliza firmas basadas en secp256k1; [BIP 340](https://github.com/bitcoin/bips/blob/master/bip-0340.mediawiki) especifica las firmas Schnorr empleadas con Taproot. Una computadora cuántica suficientemente capaz plantearía un problema para la seguridad basada en el logaritmo discreto. Esto no equivale a afirmar que SHA-256 esté “roto”, ni que detectar la palabra secp256k1 permita determinar si una billetera está expuesta.

La discusión de migración pertenece al protocolo y a su ecosistema. Al revisar las fuentes, [BIP 360](https://github.com/bitcoin/bips/blob/master/bip-0360.mediawiki) y [BIP 361](https://github.com/bitcoin/bips/blob/master/bip-0361.mediawiki) figuran como **Draft**. Su publicación no demuestra activación, consenso ni disponibilidad en una billetera. BIP 360 explica además que su propuesta no introduce por sí misma firmas poscuánticas ni resuelve todos los escenarios de exposición.

## Qué estándares son relevantes

| Estándar | Mecanismo | Uso |
| --- | --- | --- |
| [FIPS 203](https://csrc.nist.gov/pubs/fips/203/final) | ML-KEM | Establecer un secreto compartido |
| [FIPS 204](https://csrc.nist.gov/pubs/fips/204/final) | ML-DSA | Firmas digitales |
| [FIPS 205](https://csrc.nist.gov/pubs/fips/205/final) | SLH-DSA | Firmas digitales basadas en hashes |

Esos estándares no cambian automáticamente las reglas de Bitcoin. ML-KEM tampoco reemplaza una firma ni el cifrado de grandes volúmenes de datos. La adopción en un protocolo concreto debe considerar tamaños, rendimiento, verificación, consenso e interoperabilidad.

## Por qué construir un inventario

El [proyecto de migración de NCCoE](https://www.nccoe.nist.gov/applied-cryptography/migration-to-pqc) incluye el descubrimiento de activos criptográficos como una línea de trabajo. PQ Readiness Radar aporta dos vistas limitadas y comprobables: candidatos de uso en código fuente y evidencia de claves públicas en un archivo local de salidas de Bitcoin.

Desde la versión 0.2.0, **Bitcoin Exposure Lens** acepta un JSON local compatible con `listunspent`. Reconoce plantillas de salida, verifica compromisos de scripts proporcionados localmente y enlaza hashes con claves públicas visibles en otras salidas del mismo archivo. Un script conocido por la billetera no se presenta como prueba de divulgación pública.

El archivo puede contener saldos e identificadores, pero el análisis los ignora y el informe los omite. No necesita semillas ni claves privadas, no consulta la blockchain, no verifica propiedad ni historial y no cifra, firma ni migra fondos. Ninguna categoría significa que una billetera sea segura frente a ataques cuánticos. Consulta el [modelo de evidencia](bitcoin-exposure.md) y la [demo sintética](bitcoin-demo.html).

