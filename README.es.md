![SZM Library Converter](assets/szm-banner.svg)

# SZM Library Converter

[English](README.md)

Tus muestras. Tus instrumentos. Tu libertad.

Herramienta local para Linux que analiza colecciones WAV e instrumentos SFZ compatibles y los convierte a presets Decent Sampler y paquetes DSLibrary.

**Estado del desarrollo:** v1.0.0 — primera versión estable. Las 313 pruebas automatizadas se han superado localmente y en GitHub Actions (Ubuntu 24.04). Las 12 comprobaciones musicales se han superado en la plataforma de referencia: AV Linux / Debian 13, x86_64, Python 3.13.

## Funciones

- Análisis de muestras, duplicados y mapeo MIDI visual.
- Análisis de ataques, bucles de sustain y afinación con revisión manual.
- Presets Natural, Fast, Sustain opcional y Tuned con aprobación explícita.
- Muestras compartidas, informes de integridad y preferencias de escritorio.

## Instalación

Desde el directorio del proyecto, con Python 3.13 y soporte venv instalados:

```bash
bash scripts/install-linux.sh --install
```

La instalación requiere Internet. Para iniciar manualmente:

```bash
.venv/bin/python -m szm_converter.gui.main
```

Consulta la [instalación](docs/INSTALLATION.md) y la [guía de usuario](docs/USER_GUIDE.md). La plataforma de referencia superó 313 pruebas automatizadas y 12 comprobaciones musicales; otras plataformas no están certificadas.

## Demostración sintética

```bash
.venv/bin/python scripts/generate_demo.py output/SZM-Demo
```

Usa un destino nuevo. Genera 36 tonos originales, MIDI 60–71, con tres capas (-20, 0 y +20 cents). Revisa el mapeo y la afinación antes de exportar.

## Licencia y seguridad

Código bajo GPL-3.0-or-later ([LICENSE](LICENSE)). Las dependencias y contenidos de terceros conservan sus licencias. No incluye bibliotecas comerciales ni permite eludir DRM; no garantiza compatibilidad universal con Kontakt. Consulta [seguridad](docs/SECURITY.md), [dependencias](docs/THIRD_PARTY_LICENSES.md) y [contribuciones](CONTRIBUTING.md).

## Origen del proyecto

SZM nació de la necesidad de utilizar CHORIS de Rossignol Studio en Linux, sin depender de Kontakt. Su objetivo es facilitar el trabajo musical con muestras accesibles y autorizadas, sin modificar los originales. CHORIS no se incluye ni se afirma compatibilidad universal con Kontakt.

## Capturas

### Mapeo MIDI

![Mapeo MIDI](img/02-midi-mapping.png)

### Forma de onda y Sustain

![Forma de onda y Sustain](img/03-waveform.png)

### Afinación selectiva

![Afinación selectiva](img/05-tuning.png)

### Exportación

![Exportación](img/06-export.png)

El código, las imágenes propias y SZM-Demo se distribuyen bajo GPL-3.0-or-later.
