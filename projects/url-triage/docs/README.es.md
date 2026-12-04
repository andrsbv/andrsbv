# URL Triage · Español

Una herramienta de análisis inicial que revisa la estructura de enlaces sin abrirlos. Explica señales como credenciales antes del dominio, direcciones IP, puertos inusuales y alfabetos mezclados.

Desde esta carpeta, con Python 3.11+:

```bash
python -m urltriage 'hxxp://trusted.example@192.0.2.1:8080/update.exe'
python -m urltriage --file examples/urls.txt --format json
```

Funciona sin cuentas, red ni dependencias en tiempo de ejecución. Los informes ocultan credenciales, rutas, parámetros y fragmentos. El dominio y la huella SHA-256 de la entrada permanecen visibles.

La puntuación suma indicadores explicados; **no es una probabilidad de phishing**. Un enlace con puntuación cero también podría ser peligroso. No utiliza IA, no consulta reputación y no descarga páginas.

Para reportar un caso o mejorar una regla, revisa [CONTRIBUTING.md](../CONTRIBUTING.md). Usa ejemplos ficticios, nunca datos de incidentes reales. La lista completa de señales y límites está en el [README principal](../README.md).

