# Backend - Sistema de control de cansancio y uso de celular en choferes

Este repositorio contiene el backend que se ejecuta localmente en la Raspberry Pi. Su función principal es capturar información desde sensores y cámara, procesar signos de cansancio mediante visión por computadora, registrar eventos y alertas localmente, y sincronizar los datos con AWS cuando existe conectividad.

El sistema fue diseñado para funcionar de forma local, por lo que la detección de fatiga y la generación de alertas no dependen de internet. La nube se utiliza para centralizar la información y permitir su visualización desde la aplicación web.

## Estructura de archivos

```txt
backend-grupo4-main/
│
├── config/
│   └── config_loader.py
│
├── connectivity/
│   └── connectivity_checker.py
│
├── services/
│   ├── display/
│   │   └── display_service.py
│   │
│   ├── input/
│   │   ├── button_service.py
│   │   ├── camera_service.py
│   │   ├── co2_service.py
│   │   └── gps_service.py
│   │
│   └── output/
│       ├── alarm_scheduler.py
│       ├── alarm_service.py
│       ├── display_service.py
│       ├── light_service.py
│       └── speaker_service.py
│
├── setup/
│   ├── qr_scanner.py
│   └── scanner2.py
│
├── storage/
│   ├── services/
│   │   ├── alert_service.py
│   │   ├── event_service.py
│   │   ├── outbox_service.py
│   │   ├── trip_service.py
│   │   └── user_service.py
│   │
│   ├── db.py
│   ├── event_queue.py
│   ├── fatigue_logger.py
│   ├── schema.sql
│   └── sync_worker.py
│
├── tests/
│   ├── unit/
│   │   ├── test_co2_levels.py
│   │   ├── test_fatigue_score_engine.py
│   │   └── test_gps_service.py
│   │
│   ├── pantalla.py
│   ├── pantalla_2.py
│   ├── prueba_bdd.py
│   ├── test_alarm.py
│   ├── test_azul.py
│   ├── test_boton.py
│   ├── test_co2.py
│   ├── test_gps.py
│   ├── test_ld.py
│   ├── test_led_azul.py
│   ├── test_led_colores.py
│   ├── test_touch.py
│   └── ver_bdd.py
│
├── vision/
│   ├── fatigue_score_engine.py
│   └── mediapipe_detector.py
│
├── .gitignore
├── main.py
├── main_mp.py
├── requirements.txt
└── system_state.py
```

## Descripción de carpetas y archivos

### `main.py`

Archivo principal del sistema. Inicializa los servicios necesarios para el funcionamiento del dispositivo, como la base de datos local, la cámara, el GPS, el sensor de CO₂, la pantalla, la conectividad, el detector de fatiga y el sistema de alertas.

También coordina el flujo general del sistema: selección de usuario, inicio de viaje, detección, registro de eventos, generación de alertas, cierre del viaje y sincronización con AWS.

### `main_mp.py`

Versión alternativa del archivo principal. Fue utilizada durante el desarrollo para probar la integración de MediaPipe y la detección de teléfono. Contiene una variante del flujo principal de detección.

### `system_state.py`

Define la clase `SystemState`, utilizada para mantener el estado general del sistema en ejecución. Permite compartir información entre módulos, por ejemplo si la detección está activa o si el sistema se encuentra en modo configuración.

### `requirements.txt`

Contiene las dependencias necesarias para ejecutar el backend en la Raspberry Pi.

### `.gitignore`

Define los archivos y carpetas que no deben subirse al repositorio, como entornos virtuales, archivos temporales o archivos generados localmente.

## Carpeta `config/`

### `config_loader.py`

Maneja la carga y el guardado de la configuración local del dispositivo. Se utiliza para almacenar datos como el identificador del dispositivo, la matrícula del vehículo, el estado de configuración y credenciales necesarias para la conexión.

## Carpeta `connectivity/`

### `connectivity_checker.py`

Controla el estado de conectividad del dispositivo. Verifica si existen credenciales de red configuradas, intenta conectarse a WiFi y comprueba si hay conexión real a internet. Esta información se utiliza para saber cuándo se pueden sincronizar los datos pendientes con la nube.

## Carpeta `services/`

Contiene los servicios encargados de interactuar con periféricos físicos y salidas del sistema.

## Carpeta `services/input/`

Contiene los servicios que reciben información desde sensores o componentes de entrada.

### `button_service.py`

Gestiona el botón físico conectado a la Raspberry Pi. Permite detectar pulsaciones cortas y largas.

* Pulsación corta: inicia o detiene la detección y el viaje.
* Pulsación larga: activa el modo configuración mediante QR.

### `camera_service.py`

Gestiona la cámara USB mediante OpenCV. Captura frames del conductor y deja disponible la imagen más reciente para los módulos de visión por computadora y escaneo QR.

### `co2_service.py`

Gestiona el sensor CCS811. Lee valores de eCO₂ y TVOC, aplica un período inicial de estabilización y clasifica los valores de CO₂ en distintos niveles de riesgo ambiental.

Cuando detecta un cambio de nivel, registra un evento para que luego pueda ser almacenado y sincronizado.

### `gps_service.py`

Gestiona el módulo GPS conectado por puerto serial. Lee sentencias NMEA y extrae información como latitud, longitud, timestamp y velocidad. Estos datos se utilizan para asociar ubicación y velocidad a viajes, eventos y alertas.

## Carpeta `services/output/`

Contiene los servicios que generan salidas físicas o alertas hacia el usuario.

### `alarm_scheduler.py`

Decide cuándo debe dispararse una alarma según el nivel de fatiga, el estado dormido o la detección de celular. Maneja distintos intervalos de alerta según el nivel de riesgo detectado.

### `alarm_service.py`

Ejecuta físicamente las alarmas sonoras mediante el parlante conectado a la Raspberry Pi.

### `display_service.py`

Archivo relacionado con la salida por display dentro de la estructura de servicios de salida.

### `light_service.py`

Gestiona la luz RGB del dispositivo. Permite indicar estados como conectado, conectando o sin conexión.

### `speaker_service.py`

Archivo relacionado con el manejo del parlante. La lógica principal de alarmas sonoras se encuentra en `alarm_service.py`.

## Carpeta `services/display/`

### `display_service.py`

Servicio principal de la pantalla táctil. Genera las vistas locales del sistema y procesa interacciones táctiles.

Permite mostrar información como:

* estado de espera
* monitoreo activo
* nivel de fatiga
* puntaje de fatiga
* alertas
* configuración QR
* selección de usuario

También permite que el conductor seleccione su usuario antes de iniciar un viaje.

## Carpeta `setup/`

Contiene los módulos relacionados con la configuración inicial del dispositivo mediante QR.

### `qr_scanner.py`

Lee códigos QR utilizando la cámara y OpenCV. Interpreta el contenido del QR como JSON y actualiza la configuración local del dispositivo o los datos del usuario.

Permite procesar QR de instalación del vehículo y QR de usuario/hotspot.

### `scanner2.py`

Versión alternativa del scanner QR, con integración adicional con la pantalla. Fue utilizada para mostrar estados del proceso de configuración durante el escaneo.

## Carpeta `storage/`

Contiene la lógica de base de datos local, persistencia y sincronización.

### `db.py`

Inicializa y abre la base de datos SQLite local. Ejecuta el esquema definido en `schema.sql` y expone funciones para obtener conexiones a la base de datos.

### `schema.sql`

Define la estructura de la base de datos local. Incluye tablas para eventos, alertas, viajes, usuarios y cola de sincronización.

### `event_queue.py`

Archivo reservado para lógica de cola de eventos. En la versión actual, la cola principal de sincronización se gestiona mediante `outbox_service.py`.

### `fatigue_logger.py`

Permite registrar información de fatiga en un archivo de log. Fue utilizado durante las pruebas para depurar valores y comportamiento del sistema.

### `sync_worker.py`

Thread de sincronización con AWS. Revisa periódicamente la tabla de sincronización y, si existe conexión a internet, envía a la nube los eventos, alertas o viajes pendientes.

Si el envío es exitoso, marca el registro como enviado. Si falla, queda disponible para un nuevo intento.

## Carpeta `storage/services/`

Contiene servicios específicos para operar sobre las tablas de la base de datos local.

### `alert_service.py`

Contiene funciones para crear y consultar alertas en la base de datos local.

### `event_service.py`

Contiene funciones para crear y consultar eventos detectados por el sistema.

### `outbox_service.py`

Gestiona la cola de sincronización. Cada vez que se registra un evento, alerta o viaje, este servicio crea un registro pendiente para ser enviado a AWS cuando exista conectividad.

### `trip_service.py`

Gestiona la creación, actualización y cierre de viajes. Permite guardar hora de inicio, hora de fin, ubicación, usuario, vehículo y datos de velocidad.

### `user_service.py`

Gestiona los usuarios almacenados localmente en la Raspberry Pi. Se utiliza principalmente para la selección de usuario desde la pantalla táctil.

## Carpeta `vision/`

Contiene los módulos de visión por computadora y análisis de fatiga.

### `fatigue_score_engine.py`

Implementa el motor de puntaje de fatiga. Mantiene un score acumulado entre 0 y 100 a partir de eventos como bostezos, cabeceos, ojos cerrados, estado dormido y condiciones ambientales de CO₂.

También disminuye el puntaje de forma progresiva cuando no hay señales activas, evitando que el nivel de fatiga quede elevado indefinidamente.

### `mediapipe_detector.py`

Implementa la detección de signos de fatiga usando MediaPipe FaceMesh. Procesa los frames capturados por la cámara y detecta:

* cierre de ojos
* bostezos
* cabeceos
* estado dormido
* uso de celular, según la versión integrada

## Carpeta `tests/`

Contiene scripts de prueba utilizados durante el desarrollo para validar componentes individuales e integración.

### `tests/unit/`

Contiene tests unitarios de lógica crítica.

* `test_co2_levels.py`: verifica la clasificación de niveles de CO₂.
* `test_fatigue_score_engine.py`: verifica el comportamiento del motor de puntaje de fatiga.
* `test_gps_service.py`: verifica el parseo de datos GPS y conversión de coordenadas.

### Otros archivos de prueba

* `pantalla.py`: prueba básica de funcionamiento de la pantalla.
* `pantalla_2.py`: prueba de pantalla con lectura táctil.
* `prueba_bdd.py`: prueba de base de datos local.
* `test_alarm.py`: prueba de alarmas sonoras.
* `test_azul.py`: prueba de LED o salida azul.
* `test_boton.py`: prueba del botón físico.
* `test_co2.py`: prueba de lectura del sensor CCS811.
* `test_gps.py`: prueba del módulo GPS.
* `test_ld.py`: prueba relacionada con luces o display.
* `test_led_azul.py`: prueba específica del LED azul.
* `test_led_colores.py`: prueba de colores de la luz RGB.
* `test_touch.py`: prueba de lectura táctil.
* `ver_bdd.py`: script para inspeccionar el contenido de la base de datos local.

11. Cuando hay internet, se sincronizan los datos pendientes con AWS.
