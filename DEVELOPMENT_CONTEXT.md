# SZM Library Converter — contexto de desarrollo

Fecha de referencia: 2026-11-27. Estado: v0.8 publicado localmente; v0.9 en desarrollo. Este documento es una memoria técnica interna, no una licencia ni un README público.

## Origen y objetivos

El proyecto nació de la adaptación personal de CHORIS de Rossignol Studio, una biblioteca vocal Kontakt, a Decent Sampler en Linux. La experiencia motivó un conversor general de bibliotecas de muestras, local, accesible mediante GUI y destinado a ser libre y de código abierto. No se presupone permiso para redistribuir CHORIS, sus muestras ni sus gráficos. Licencia del código elegida: GPL-3.0-or-later.

## Principios de seguridad

- No modificar las muestras originales ni sobrescribir exportaciones existentes.
- No eludir DRM ni prometer compatibilidad universal con formatos propietarios.
- Analizar y proponer; permitir revisión manual y preservar la expresión musical.
- Las correcciones Tuned requieren aprobación explícita por muestra y selección explícita al exportar. Solo las propuestas elegibles se pueden aprobar; las categorías preserve, preserve_expression, review y mandatory_review no son aprobables.
- Sustain requiere selección explícita y análisis válido. Las aprobaciones, confirmaciones de mapping y selecciones Sustain/Tuned no se restauran entre sesiones.
- Mantener informes obligatorios y verificaciones de integridad SHA-256 de origen. El informe registra el resultado del motor, no sustituye una auditoría independiente posterior.
- No incluir muestras de terceros, archivos generados ni entornos virtuales en Git.

## Arquitectura

Python con numpy, scipy, soundfile, librosa; GUI PySide6==6.12.0. Dependencias y locks separados para motor y GUI. El motor y la GUI mantienen responsabilidades separadas.

| Área | Módulos (dentro de szm_converter/) |
|---|---|
| Análisis y mapping | analyzer.py, naming.py, mapping.py, duplicates.py, sidecars.py, wav_metadata.py |
| Ataque y bucles | onset.py, loops.py, sustain.py |
| Afinación | pitch.py, pitch_scan.py, fine_pitch.py, temporal_pitch.py, consensus.py, tuning.py, tuning_export.py |
| Conversión y empaquetado | converter.py, packager.py, sfz.py, sfz_export.py, integrity.py |
| GUI y trabajo en segundo plano | gui/main.py, theme.py, worker.py, backend.py |
| Mapping visual | gui/mapping.py, midi_map.py |
| Audio | gui/acoustic_backend.py, audio_backend.py, audio_page.py, waveform.py |
| Tuning | gui/tuning_backend.py, tuning_page.py, tuning_meter.py, tuning_approval.py |
| Exportación | gui/export_backend.py, export_page.py |
| Preferencias | gui/settings.py, settings_page.py |

Flujo GUI: Source → Analysis → Mapping → Audio → Tuning → Export; Settings gestiona preferencias. Natural conserva características originales; Fast optimiza el inicio; Sustain incorpora bucles validados; Tuned deriva de Natural con correcciones aprobadas, sin incorporar bucles automáticamente. Los cuatro presets comparten muestras exportadas.

## Plataforma y ejecución

Plataforma de referencia validada: AV Linux MX Edition 25 Ease, Debian 13, XFCE, x86_64. No implica certificación de otras distribuciones. Desde la raíz del repositorio:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-gui.txt
OPENBLAS_NUM_THREADS=1 python -m szm_converter.gui.main
```

La creación del entorno se destina a instalaciones nuevas; no recrear el entorno existente innecesariamente. Lanzador por usuario, sin sudo:

```bash
./scripts/install-desktop.sh
./scripts/uninstall-desktop.sh
```

Icono oficial Acoustic: assets/szm-library-converter.svg. El lanzador usa el intérprete del entorno virtual del repositorio. La desinstalación retira el lanzador y su icono instalado, no el código, preferencias ni bibliotecas. Si se mueve el repositorio, reinstalar el lanzador.

## Configuración v0.8

QSettings: organización SZM, aplicación SZM Library Converter. Preferencias de geometría, carpetas de origen (separadas para WAV y SFZ), destino y empaquetado DSLibrary. Las carpetas recordadas son puntos de partida del diálogo, no selecciones automáticas. El informe de conversión es obligatorio. Restaurar valores predeterminados elimina preferencias y rutas recordadas. No se guardan autorizaciones acústicas.

Incidencia SZM-v080-001: preferencias bajo general/ reaparecían activadas al reiniciar. Se observaron claves General/ y general/; probable conflicto con la sección especial General de QSettings. Se migraron a preferences/ y se añadió una prueba entre procesos con XDG_CONFIG_HOME aislado. Validación de reinicio 7/7. No atribuir el fallo al aviso del portal sin evidencia.

## Validación de referencia

Fixture: tests/fixtures/generate_reference.py; biblioteca local output/SZM-Reference-Source. 36 WAV, 12 notas cromáticas C4–B4, tres capas Low (1–42), Medium (43–84), High (85–127). Desviaciones nominales: −20, 0, +20 cents. Aprobar solo las 12 Low de las propuestas de afinación. No redistribuir exportaciones de terceros.

Última exportación: output/GUI-Final-v080. Cuatro presets, 36 WAV compartidos, dos informes JSON y DSLibrary. Validación musical 12/12 en Decent Sampler; 36 bucles aplicados; 12 correcciones aprobadas y 24 zonas conservadas. Correcciones registradas +19.139 a +19.469 cents. source_integrity: valid=true, checked=36, errors=[]; source_audio_modified=false. Prueba CRC del paquete: Done testing. No es un nuevo cálculo independiente de SHA-256.

Resultados v0.8: 278 pruebas automatizadas (2.421 s), git diff --check sin salida; Settings 8/8, migración QSettings 7/7, Export 10/10, seguridad acústica 6/6, lanzador 6/6, desinstalación/reinstalación 8/8. Evolución de pruebas: 251 → 265 → 266 → 278. Validación limitada a los casos y plataforma probados.

```bash
source .venv/bin/activate
git diff --check
QT_QPA_PLATFORM=offscreen OPENBLAS_NUM_THREADS=1 python -m unittest discover -s tests -q
```

## Metodología de trabajo

1. Inspeccionar código real y estado Git antes de diseñar cambios.
2. Reutilizar motores existentes; mantener cambios pequeños y respaldos fuera del repositorio.
3. Validar coincidencias exactas al aplicar parches; compilar Python y ejecutar pruebas.
4. Probar GUI y comportamiento musical con biblioteca sintética; revisar informes y proteger originales.
5. Revisar git diff y archivos nuevos antes de añadirlos; commit y etiqueta solo tras validación.
6. Actualizar este documento al cerrar cada versión. No asumir acceso a la máquina del usuario desde ChatGPT.

## Historial Git verificado

Auditoría previa al cierre v0.8: 24 commits, 23 etiquetas, rama main. HEAD 4a82598. Historial en orden inverso:

```text
4a82598 (HEAD -> main, tag: v0.7.5) Release v0.7.5: approved tuning corrections and GUI export integration
29474e2 (tag: v0.7.4) v0.7.4: Integrate graphical tuning analysis
7ff317f (tag: v0.7.3) Add graphical Sustain export and integrity tests v0.7.3
f7aa214 (tag: v0.7.2) Add real audio waveform and loop visualization v0.7.2
3c9cc50 (tag: v0.7.1) Add graphical sustain loop analysis v0.7.1
6dcedd6 (tag: v0.6.6) Add automatic acoustic library conversion v0.6.6
0076580 (tag: v0.6.5) Add graphical acoustic analysis and MIDI mapping v0.6.5
68cb1e9 (tag: v0.6.4) Add graphical SFZ conversion and packaging v0.6.4
d2b6785 (tag: v0.6.3) Add visual MIDI mapping and progress contrast v0.6.3
ee87f10 (tag: v0.6.2) Connect GUI to background analysis engine v0.6.2
0188f7c (tag: v0.6.1) Add Qt desktop interface v0.6.1
e0c2d51 (tag: v0.5.0) Add SFZ import and Decent Sampler export v0.5.0
9e66412 (tag: v0.4.0) Add validated DSLibrary packaging v0.4.0
c4cf7b4 (tag: v0.3.6) Complete safe tuning export v0.3.6
2e429d8 Add SHA-256 integrity and synthetic calibration instrument
d52fc54 (tag: v0.3.5) Add non-destructive tuning consensus engine v0.3.5
20a1318 (tag: v0.3.4) Add temporal pitch stability analysis v0.3.4
e5e9e3c (tag: v0.3.3) Add fine spectral pitch estimation v0.3.3
88f94ba (tag: v0.3.2) Add non-destructive tuning assessment v0.3.2
6c9effa (tag: v0.3.1) Add musically validated sustain export v0.3.1
840729b (tag: v0.3.0) Add validated sustain loop analysis v0.3.0
7e71beb (tag: v0.2.0) Add validated Decent Sampler export v0.2.0
fa71b9b (tag: v0.1.6) Add exact file and audio duplicate detection v0.1.6
48c6382 (tag: v0.1.5) Initial sample analysis and mapping engine v0.1.5
```

## Inventario verificado antes del cierre

Archivos ya rastreados:

```text
.gitignore
requirements-gui-lock.txt
requirements-gui.txt
requirements-lock.txt
requirements.txt
szm_converter/__init__.py
szm_converter/analyzer.py
szm_converter/consensus.py
szm_converter/converter.py
szm_converter/duplicates.py
szm_converter/fine_pitch.py
szm_converter/gui/__init__.py
szm_converter/gui/acoustic_backend.py
szm_converter/gui/audio_backend.py
szm_converter/gui/audio_page.py
szm_converter/gui/backend.py
szm_converter/gui/export_backend.py
szm_converter/gui/export_page.py
szm_converter/gui/main.py
szm_converter/gui/mapping.py
szm_converter/gui/midi_map.py
szm_converter/gui/theme.py
szm_converter/gui/tuning_approval.py
szm_converter/gui/tuning_backend.py
szm_converter/gui/tuning_meter.py
szm_converter/gui/tuning_page.py
szm_converter/gui/waveform.py
szm_converter/gui/worker.py
szm_converter/integrity.py
szm_converter/loops.py
szm_converter/mapping.py
szm_converter/naming.py
szm_converter/onset.py
szm_converter/packager.py
szm_converter/pitch.py
szm_converter/pitch_scan.py
szm_converter/sfz.py
szm_converter/sfz_export.py
szm_converter/sidecars.py
szm_converter/sustain.py
szm_converter/temporal_pitch.py
szm_converter/tuning.py
szm_converter/tuning_export.py
szm_converter/wav_metadata.py
tests/fixtures/generate_reference.py
tests/test_consensus.py
tests/test_converter.py
tests/test_duplicates.py
tests/test_fine_pitch.py
tests/test_gui_sustain_export.py
tests/test_gui_tuning_approval.py
tests/test_gui_tuning_backend.py
tests/test_integrity.py
tests/test_loop_sample_rates.py
tests/test_loops.py
tests/test_mapping.py
tests/test_naming.py
tests/test_onset.py
tests/test_packager.py
tests/test_pitch.py
tests/test_sfz.py
tests/test_sfz_export.py
tests/test_sustain.py
tests/test_temporal_pitch.py
tests/test_tuning.py
tests/test_tuning_export.py
tests/test_wav_metadata.py
```

Archivos nuevos de v0.8 antes de este documento:

```text
assets/szm-library-converter.svg
scripts/install-desktop.sh
scripts/uninstall-desktop.sh
szm_converter/gui/settings.py
szm_converter/gui/settings_page.py
tests/test_gui_export_settings.py
tests/test_gui_settings.py
tests/test_gui_settings_process.py
```

Modificados: gui/main.py y gui/export_page.py (bajo szm_converter/). La auditoría no encontró README.md ni licencia en la raíz. .gitignore excluye .venv, cachés, output, reports, audio, formatos Kontakt, dspreset y dslibrary.

## Versionado y hoja de ruta

Registro histórico: la GUI estaba en desarrollo antes del cierre de v0.8. Versión final 0.8.0, etiqueta v0.8. No cambiar automáticamente export_version 0.7.5 ni VERSION 0.7.5 de tuning_approval.py; los componentes tienen sus propias referencias de versión y no se modificaron sus motores en esta etapa. Sustain report version 0.3.1 y tuning_export_version 0.3.6.

Hitos cerrados: v0.1 análisis, v0.2 conversión, v0.3 acústica/afinación, v0.4 DSLibrary, v0.5 SFZ, v0.6 GUI Qt, v0.7.1 análisis Sustain, v0.7.2 waveform, v0.7.3 exportación Sustain, v0.7.4 afinación gráfica, v0.7.5 correcciones aprobadas. 11/14 hitos (78.6%, por conteo, no esfuerzo).

v0.8: integración de escritorio y preferencias, cerrada en 1cdc379; 278 pruebas superadas.

v0.9: integración y documentación cerrada en 239c63f, etiqueta v0.9; 313 pruebas y 12 comprobaciones musicales superadas. v1.0: publicación GitHub tras revisión de licencia, contenidos y seguridad; no publicar muestras o gráficos sin autorización.

## Retomar en otra conversación

Adjuntar este documento y, si es necesario, los archivos de código relevantes o una auditoría actualizada. Indicar la tarea siguiente. Verificar primero git status --short, git log -1 --oneline, git tag --list y versión GUI. Los resultados históricos no sustituyen pruebas actuales. Mantener el trabajo en español y proporcionar comandos reproducibles, con rutas entre comillas. No cambiar motores acústicos sin motivo y pruebas específicas. Actualizar el estado de cierre de v0.8 una vez confirmados commit y etiqueta.


## Actualización v0.9 — Batch 03

La etiqueta v0.8 corresponde al commit 1cdc3793c2ac418b4fda5752871c9c7a4952bc3c; 278 pruebas. Los párrafos anteriores sobre cierre pendiente son históricos y quedan superados. Batch 01: 305 pruebas; Batch 02: 306 pruebas, instalador candidato y auditoría. Batch 03: GPL-3.0-or-later, documentación y protección de informes. Pendientes: instalación limpia, Qt mínimo, validación musical, derechos de recursos, privacidad Git y cierre v0.9. No se ha publicado en GitHub.

## Batch 04

Qt Essentials validado en instalación aislada; requisitos mínimos actualizados. Generador original de 36 WAV verificado por SHA-256, formato y frecuencia. Pendiente validación musical en Decent Sampler y cierre v0.9.

## Candidato v0.9.0

Batch 05 automático y revisión manual aprobados. SZM-v090-001: refinamiento de fase Sustain cuando falla la búsqueda original; regresión cromática incorporada (313 pruebas). Base a034536. Cierre Git realizado en 239c63f, etiqueta v0.9.

## Preparación pública v1.0

PUB-001: referencias documentales históricas aclaradas. PUB-002: el titular autorizó conservar la identidad Git y el historial íntegro. No reescribir commits ni etiquetas. Derechos de distribución posteriormente confirmados en el cierre v1.0.0. Publicación aún no realizada.

Batch 06-D: identidad visual negra y dorada y lema aprobados; documentación bilingüe y CI preparados. Validación remota pendiente.

## Cierre v1.0.0

Batch 06-E completado: instalación limpia, 313 pruebas, 12 comprobaciones musicales y SHA-256 verificados. El titular autorizó distribuir código, icono, cabecera, capturas, identidad gráfica y SZM-Demo bajo GPL-3.0-or-later y confirmó los derechos necesarios. Autorizó conservar la identidad Git y el historial íntegro. Capturas v1.0.0 seleccionadas; las anteriores quedan locales. CI remoto y publicación pendientes.
