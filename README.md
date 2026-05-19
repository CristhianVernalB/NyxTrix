# NyxTrix

[![Python](https://img.shields.io/badge/Python-3.x-blue.svg?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-Procesamiento-5E9621.svg?style=for-the-badge&logo=ffmpeg&logoColor=white)](https://ffmpeg.org/)
[![Google Gemini](https://img.shields.io/badge/Google%20Gemini-IA%20Visual-8E75C2.svg?style=for-the-badge&logo=google&logoColor=white)](https://aistudio.google.com/)
[![Edge TTS](https://img.shields.io/badge/Edge%20TTS-Sintesis%20Voz-0078D7.svg?style=for-the-badge&logo=microsoft-edge&logoColor=white)](https://github.com/rany2/edge-tts)
[![Licencia](https://img.shields.io/badge/Licencia-No%20Comercial-D83B01.svg?style=for-the-badge)](LICENSE)

Una herramienta de línea de comandos altamente experimental y en fase de pruebas técnicas (Proof of Concept), diseñada exclusivamente con fines educativos, de investigación académica y estudio personal sobre el procesamiento de flujos multimedia, análisis de metadatos y generación automatizada de narración asistida por Inteligencia Artificial (Gemini y Edge TTS).

---

> **Descargo de Responsabilidad (Disclaimer):**
> Este proyecto es una prueba de concepto (PoC) de carácter estrictamente experimental, desarrollada de forma exclusiva con propósitos académicos y de investigación personal sobre el procesamiento digital de señales de video, interacción experimental con APIs de modelos de lenguaje y automatización de tareas de consola. El autor no promueve, apoya ni se responsabiliza de ninguna forma por el uso que terceros den a esta herramienta, incluyendo la descarga, manipulación o redistribución no autorizada de contenido multimedia protegido por derechos de autor. El uso de este software se realiza bajo el propio riesgo y responsabilidad exclusiva del usuario.

---

## Caracteristicas Principales

### 1. Modulo de Descargas (Comando: `download`)
- Descarga automatizada de flujos de video locales orientada al archivado personal a partir de una lista de referencias en texto plano.
- Filtrado básico de caracteres especiales en los títulos de archivos generados.
- Soporte opcional para el paso de credenciales de sesión en formato Netscape Cookies con fines de depuración y acceso en entornos de pruebas.

### 2. Modulo de Procesamiento Digital de Senales (Comando: `process`)
- **Limpieza de Metadatos (Metadata Stripping)**: Remoción completa de metadatos globales, marcas de software de edición de terceros y metadatos no esenciales para estudios de privacidad.
- **Filtros de Distorsion Digital (`--uniquify` / `--extreme`)**: Aplicación de transformaciones geométricas ligeras, ajustes cromáticos, distorsión esférica de lente, adición de ruido estocástico y alteración controlada de la tasa de reproducción tanto de video como de audio (Pitch shifting) para evaluar algoritmos de reconocimiento y huellas digitales.
- **Formateado y Adaptacion Estructural**: Remuestreo a relaciones de aspecto verticales (9:16) con desenfoque de fondo gaussiano adaptativo para pruebas de adaptación de pantalla.
- **Superposiciones**: Incorporación de marcas de agua personalizadas y recortes paramétricos de márgenes externos para control de áreas de interés.

### 3. Modulo de Edicion Asistida por IA (Comando: `ai-edit`)
- **Analisis Visual Cognitivo**: Extracción de fotogramas clave para su procesamiento y descripción semántica mediante modelos visuales (Gemini).
- **Sintesis de Voz Localizada**: Generación de narraciones fluidas sincronizadas mediante Edge TTS a partir del guion estructurado.
- **Sincronizacion Pro (`--pro`)**: Algoritmos matemáticos de ajuste de duración de video, mezcla de audio multipista y renderizado de subtítulos estilizados dinámicos en formato SRT.

---

## Instalacion y Requisitos

1. **Python 3.x**
2. **FFmpeg**: Debe estar disponible e instalado en las variables de entorno del sistema (`PATH`).
3. Instalar las dependencias de Python requeridas para el análisis y procesamiento:
   ```bash
   pip install -r requirements.txt
   ```

---

## Uso y Ejemplos

El punto de entrada del sistema es `main.py`:

```bash
python main.py [comando] [opciones]
```

### Comandos Disponibles:
- `download`: Descarga videos desde una plantilla txt configurada.
- `process`: Aplica filtros de procesado de señal, redimensionamiento y remoción de metadatos.
- `ai-edit`: Utiliza modelos visuales e inferencia para generar guiones y síntesis de voz sincronizada.

### Ejemplos Prácticos de Estudio:

**1. Descarga para archivado local (usa `config/enlaces.txt` por defecto):**
```bash
python main.py download
```

**2. Procesamiento vertical y aplicación de filtros de señal:**
```bash
python main.py process video.mp4 --format-vertical --uniquify
```

**3. Procesamiento masivo recursivo con distorsión extrema y prefijos personalizados:**
```bash
python main.py process "C:\MisVideos" -r --extreme --mirror --prefix "procesado_"
```

**4. Generacion de narracion sintetica y analisis visual (requiere configurar `GEMINI_API_KEY`):**
```bash
python main.py ai-edit mi_video.mp4 --pro
```

---

## Opciones del Modulo `process`

| Opción | Descripción |
| :--- | :--- |
| `input` | Archivo multimedia o directorio raíz a procesar (Obligatorio). |
| `-o`, `--output` | Carpeta destino de salida (Opcional). |
| `-r`, `--recursive` | Procesamiento recursivo de subdirectorios. |
| `--uniquify` | Filtros de procesado básico (crop 5%, ruido estocástico, viñeta, speedup 7%). |
| `--extreme` | Filtros de procesado avanzado (warp, hue shift, reverberación de audio). |
| `--mirror` | Espejado horizontal del flujo visual. |
| `--format-vertical` | Adaptación a formato 9:16 con fondo borroso gaussiano. |
| `--text "TXT"` | Superposición de cadena de caracteres estática superior. |
| `--follow-text "TXT"`| Superposición de texto secundario inferior de marca. |
| `--crop-top N` | Recorte paramétrico del N% superior del fotograma. |
| `--crop-bottom N` | Recorte paramétrico del N% inferior del fotograma. |
| `--watermark` | Superposición de marca de agua móvil de depuración. |
| `--hw-accel` | Aceleración de codificación mediante hardware compatible AMD (AMF). |

---

## Estructura de Archivos y Directorios

- `src/`: Arquitectura lógica modularizada del procesador.
- `config/`: Archivos y plantillas de configuración local (las cookies y enlaces reales del usuario se omiten).
- `main.py`: Script de ejecución principal del sistema.
- Directorios locales temporales y de salida (omitidos del repositorio de Git): `ig/`, `ig_procesados/`, `tk_procesados/`, `temp_ai_editor/`.
