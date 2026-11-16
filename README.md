# Taller 5 - Conexión IoT

Proyecto de telemetría para un ESP32. El backend recibe lecturas cada 10 segundos, guarda el histórico en MongoDB y usa Redis como segunda base de datos clave-valor para la última lectura. Un panel web consulta la API por polling cada 10 segundos.


## Requisitos para ejecución local

- Python 3.10 o posterior.
- MongoDB y Redis. `compose.yaml` permite levantarlos con Docker Compose si está instalado. También se pueden usar servidores externos mediante variables de entorno.

## Iniciar

### En esta máquina Windows

Abre PowerShell en la carpeta del proyecto y ejecuta:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\start-demo.ps1
```

Abre la URL local que imprime el script. Para ver lecturas de prueba, en otra terminal ejecuta `python scripts/simulate_sensor.py --count 10` y actualiza el panel si hace falta. Para crear una **nueva** URL temporal pública, ejecuta `powershell -ExecutionPolicy Bypass -File .\scripts\start-demo.ps1 -Public` y deja abierta esa terminal. La URL anterior deja de servir cuando termina su túnel.

Si el script indica que faltan dependencias, ejecuta `python -m pip install -r requirements.txt` y repítelo. Si el puerto 8000 ya está ocupado por este mismo backend, el script lo reutiliza.

### En otra máquina con Docker Compose

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
docker compose up -d mongodb redis
uvicorn backend.main:app --reload
```

Si las bases están en otros puertos o servidores, configura `MONGODB_URI`, `MONGODB_DATABASE` y `REDIS_URL` antes de iniciar. Los valores de ejemplo están en `.env.example`; la aplicación lee variables de entorno, no carga ese archivo automáticamente. El panel queda en `http://localhost:8000` y la documentación de API en `http://localhost:8000/docs`.

## API

`POST /sensor-data` recibe:

```json
{
  "deviceId": "esp32_1",
  "temperatura": 23.45,
  "humedad": 56.78,
  "nivelAgua": 2
}
```

Devuelve `201` con esos valores, `id` y `receivedAt` en UTC. El timestamp corresponde a la recepción en el servidor. El nivel de agua es un entero de 0 a 4: 0%, 25%, 50%, 75% y 100%. Por decisión del equipo, `temperatura` se interpreta en grados Celsius (°C). Una entrada inválida devuelve `422`; si MongoDB falla durante una operación devuelve `503`.

- `GET /sensor-data/latest`: última lectura global o de `?deviceId=esp32_1`. Devuelve `404` si no hay datos.
- `GET /sensor-data`: histórico reciente, ordenado del más nuevo al más antiguo. Acepta `?deviceId=esp32_1&limit=10`; límite de 1 a 100, por defecto 10.

Ejemplo desde PowerShell:

```powershell
$body = @{ deviceId = 'esp32_1'; temperatura = 23.45; humedad = 56.78; nivelAgua = 2 } | ConvertTo-Json
Invoke-RestMethod -Uri http://localhost:8000/sensor-data -Method Post -ContentType 'application/json' -Body $body
Invoke-RestMethod -Uri http://localhost:8000/sensor-data/latest
```

## Función de las bases de datos

MongoDB mantiene todos los documentos en `sensor_readings` y tiene índices para las consultas recientes globales y por dispositivo. Redis guarda por 30 segundos la última lectura global y por dispositivo. Si Redis falla, la API sigue leyendo MongoDB. La escritura en MongoDB debe terminar antes de responder `201`.

## Panel

El panel muestra lectura actual, diez registros, gráfico de tendencia, estado de conexión y agua baja cuando `nivelAgua` es 0 o 1. Permite elegir un dispositivo y configurar un umbral de temperatura en °C que se guarda solo en el navegador. La pantalla señala cuando una lectura tiene más de 30 segundos.

Para demostrar actualizaciones sin un ESP32 físico, ejecuta `python scripts/simulate_sensor.py --count 10` en otra terminal. El simulador envía una lectura cada 10 segundos; omite `--count` para dejarlo en ejecución hasta `Ctrl+C`. Las lecturas de demostración quedan guardadas en MongoDB con `deviceId=esp32_demo`.

## Presentación y despliegue


Para una presentación fuera de la red local, se puede ejecutar `cloudflared tunnel --url http://localhost:8000` después de iniciar las bases y el servidor. Cloudflare muestra una URL temporal que se comparte con el profesor. El ESP32 debe enviar su POST a esa URL seguida de `/sensor-data`. La terminal del túnel debe mantenerse abierta. Antes de compartirla, comprueba con un POST desde otra red que el dispositivo alcanza el endpoint.
Un túnel temporal puede dejar de funcionar al cerrar los procesos o cambiar cuando se reinicie `cloudflared`; comprueba siempre la nueva URL antes de la presentación.
