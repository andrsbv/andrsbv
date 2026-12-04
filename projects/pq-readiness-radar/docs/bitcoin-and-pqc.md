# Bitcoin, seguridad cuántica y el alcance del proyecto

Revisión de fuentes: **3 de diciembre de 2026**. Este documento es contexto técnico, no una recomendación de inversión ni una guía para mover fondos.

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

El [proyecto de migración de NCCoE](https://www.nccoe.nist.gov/applied-cryptography/migration-to-pqc) incluye el descubrimiento de activos criptográficos como una línea de trabajo. PQ Readiness Radar contribuye a una parte pequeña y concreta: hacer visibles candidatos de uso en código fuente y documentar las preguntas para una revisión.

No lee semillas, claves privadas, saldos ni UTXO; no consulta la blockchain; no calcula una fecha para un ataque; no cifra, firma ni migra fondos. Su regla secp256k1 sirve para iniciar una conversación sobre el protocolo que usa esa curva.

