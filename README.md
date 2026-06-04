# TP5 — FreeRTOS, UART y protocolo serie en STM32F103

**Sistemas Embebidos — Ingeniería Electrónica**
**Integrantes:**
- Maximo Mariani — LU 1151848
- Santiago Bolanca — LU 1176307

**Docente:** Dr. Ing. Leonardo J. Amet
**Plataforma:** STM32F103C8T6 Blue Pill
**Toolchain:** `arm-none-eabi-gcc` + libopencm3 + FreeRTOS

## Resumen

Este TP implementa un protocolo serie sobre UART para comunicar la Blue Pill con
una PC. El firmware usa FreeRTOS para separar recepción por interrupción,
parsing byte a byte, lógica de aplicación, transmisión y manejo de actuadores.

La trama usada por el protocolo es:

```text
@LL:TTT:PAYLOAD:CC\n
```

- `LL`: longitud hexadecimal de `TTT:PAYLOAD`.
- `TTT`: tipo de mensaje (`CMD`, `DAT`, `EVT`, `STS`, `ACK`, `ERR`).
- `PAYLOAD`: contenido ASCII del mensaje.
- `CC`: checksum XOR calculado sobre `LL:TTT:PAYLOAD`.

La entrega final corresponde a la **Etapa 3: integración del protocolo en el
firmware FreeRTOS y prueba serie contra la placa**.

## Estructura actual

La entrega está organizada así:

```text
BLUEPILL/
├── bluepill-freertos-ros2-alumnos/
│   └── firmware/
│       ├── Makefile
│       ├── app/
│       ├── config/
│       ├── drivers/
│       ├── platform/
│       ├── protocol/
│       │   ├── protocol.c
│       │   ├── protocol.h
│       │   ├── parser.c
│       │   └── parser.h
│       ├── main.c
│       └── third_party/
└── tp5-embebidos-mariani/
    ├── README.md
    ├── codigo/
    │   ├── firmware/
    │   │   ├── config/
    │   │   │   └── app_config.h
    │   │   └── protocol/
    │   │       ├── protocol.c
    │   │       ├── protocol.h
    │   │       ├── parser.c
    │   │       └── parser.h
    │   ├── host_tests/
    │   │   ├── Makefile
    │   │   ├── cs.py
    │   │   ├── test_protocol.c
    │   │   └── test_parser.c
    │   └── serial_test/
    │       └── tp5_serial_test.py
    ├── evidencia/
    │   ├── etapa1/
    │   │   └── test_protocol.txt
    │   ├── etapa2/
    │   │   └── test_parser.txt
    │   └── etapa3/
    │       ├── Picocom.png
    │       ├── PyScriptOK.png
    │       └── make_size.txt
    └── informe/
        ├── Informe_TP5_Mariani-Bolanca.docx
        └── Informe_TP5_Mariani-Bolanca.pdf
```

Notas:

- `codigo/firmware/protocol/` contiene la implementación entregada del
  protocolo y del parser.
- `codigo/host_tests/` contiene tests de PC para validar las Etapas 1 y 2 sin
  FreeRTOS ni hardware.
- `codigo/serial_test/tp5_serial_test.py` prueba el protocolo contra la placa
  por UART.
- `bluepill-freertos-ros2-alumnos/firmware/` contiene el firmware integrado que
  se compila y flashea en la Blue Pill.
- `evidencia/` contiene salidas de tests, captura de monitor serie, captura del
  script Python y uso de memoria.
- `informe/` contiene el informe final en PDF y DOCX.

## Archivos modificados del esqueleto

La implementación de alumno se concentró en:

- `firmware/protocol/protocol.c`
  - `protocol_compute_checksum()`: calcula XOR byte a byte sobre
    `LL:TTT:PAYLOAD`.
  - `protocol_encode_frame()`: arma tramas `@LL:TTT:PAYLOAD:CC\n`.
  - `protocol_decode_body()`: convierte `TTT:PAYLOAD` a
    `protocol_message_t`.
- `firmware/protocol/parser.c`
  - `parser_consume_byte()`: implementa la máquina de estados byte a byte.
  - Helpers de validación, conversión hexadecimal, resincronización y armado de
    mensajes.

El resto del firmware integra esas funciones con las tareas FreeRTOS, las colas,
el driver UART, los comandos de aplicación y el LED de estado en `PC13`.

## Prerrequisitos

- `arm-none-eabi-gcc`, `arm-none-eabi-objcopy`, `arm-none-eabi-size` y `make`
  disponibles en el `PATH`.
- `gcc` disponible para correr los tests de host.
- `python3` y `pyserial` para el script de prueba serie:

```bash
pip install pyserial
```

- OpenOCD disponible en el sistema.
- ST-Link V2 conectado a la Blue Pill por SWD.
- Adaptador USB-Serial conectado a `PA9`, `PA10` y `GND`.
- En WSL2, los dispositivos USB deben estar adjuntos con `usbipd`.

La estructura esperada de carpetas es:

```text
~/BLUEPILL/bluepill-freertos-ros2-alumnos/
~/BLUEPILL/tp5-embebidos-mariani/
```

## Tests de host

Los tests compilan solamente `protocol.c` y `parser.c` con `gcc`, sin FreeRTOS
ni placa. Sirven para verificar la lógica del protocolo antes de flashear.

Desde la carpeta de tests:

```bash
cd ~/BLUEPILL/tp5-embebidos-mariani/codigo/host_tests
make run
```

Resultados registrados:

```text
Etapa 1: 18 OK, 0 FALLA
Etapa 2: 20 OK, 0 FALLA
```

Para regenerar evidencia:

```bash
cd ~/BLUEPILL/tp5-embebidos-mariani/codigo/host_tests
make test_protocol 2>&1 | tee ../../evidencia/etapa1/test_protocol.txt
./test_protocol 2>&1 | tee -a ../../evidencia/etapa1/test_protocol.txt

make test_parser 2>&1 | tee ../../evidencia/etapa2/test_parser.txt
./test_parser 2>&1 | tee -a ../../evidencia/etapa2/test_parser.txt
```

## Integración al firmware base

Los archivos implementados se copian sobre el firmware de la cátedra:

```bash
cp ~/BLUEPILL/tp5-embebidos-mariani/codigo/firmware/protocol/protocol.c \
   ~/BLUEPILL/bluepill-freertos-ros2-alumnos/firmware/protocol/protocol.c

cp ~/BLUEPILL/tp5-embebidos-mariani/codigo/firmware/protocol/parser.c \
   ~/BLUEPILL/bluepill-freertos-ros2-alumnos/firmware/protocol/parser.c
```

Los `.h` y `app_config.h` de `codigo/firmware/` quedan como copia de referencia
para compilar los tests de host.

## Compilación

Desde la carpeta del firmware:

```bash
cd ~/BLUEPILL/bluepill-freertos-ros2-alumnos/firmware
make clean
make
```

El `Makefile` genera los artefactos en `bin/`:

- `main.elf`
- `main.bin`
- `main.hex`
- `main.map`
- Objetos intermedios de `app/`, `drivers/`, `platform/`, `protocol/` y
  FreeRTOS.

Para guardar el uso de memoria dentro de la carpeta de evidencia:

```bash
cd ~/BLUEPILL/bluepill-freertos-ros2-alumnos/firmware
make size 2>&1 | tee ~/BLUEPILL/tp5-embebidos-mariani/evidencia/etapa3/make_size.txt
```

Salida registrada actualmente:

```text
   text    data     bss     dec     hex filename
  20753      96   10624   31473    7af1 bin/main.elf
```

## Flash

El `Makefile` programa la placa con OpenOCD y ST-Link:

```bash
cd ~/BLUEPILL/bluepill-freertos-ros2-alumnos/firmware
make flash
```

En WSL2, antes de flashear hay que adjuntar el ST-Link desde PowerShell
administrador:

```powershell
usbipd list
usbipd attach --wsl --busid <BUSID>
```

## Monitor serie

Conectar el adaptador USB-Serial:

| Adaptador USB-Serial | Blue Pill | Función |
|---|---|---|
| RX | PA9 | USART1 TX |
| TX | PA10 | USART1 RX |
| GND | GND | Referencia común |

Luego abrir la consola:

```bash
picocom -b 115200 /dev/ttyUSB0
```

Para salir de `picocom`: `Ctrl+A` y luego `Ctrl+X`.

## Prueba serie automatizada

El script `tp5_serial_test.py` envía comandos válidos e inválidos, calcula los
checksums automáticamente y muestra las respuestas no periódicas de la placa.

```bash
python3 ~/BLUEPILL/tp5-embebidos-mariani/codigo/serial_test/tp5_serial_test.py /dev/ttyUSB0
```

El script prueba:

- `ping`, con respuesta `ACK` y payload `pong=1`.
- `led=on`, `led=off` y `led=toggle`, con respuesta `ACK` y payload `cmd=ok`.
- `status?`, con respuesta `STS` y contadores internos.
- Comando desconocido, con respuesta `ERR`.
- Tipo inesperado, con respuesta `ERR`.
- Resincronización con basura antes de la trama.
- Resincronización con un `@` en medio de una trama parcial.

## Protocolo implementado

Ejemplos de tramas usadas en la consigna y en los tests:

| Mensaje | Trama |
|---|---|
| `CMD ping` | `@08:CMD:ping:52\n` |
| `CMD led=on` | `@0A:CMD:led=on:6A\n` |
| `CMD led=off` | `@0B:CMD:led=off:07\n` |
| `CMD led=toggle` | `@0E:CMD:led=toggle:7D\n` |
| `CMD status?` | `@0B:CMD:status?:13\n` |
| `ACK pong=1` | `@0A:ACK:pong=1:22\n` |
| `ACK cmd=ok` | `@0A:ACK:cmd=ok:6B\n` |
| `ERR code=unknown_cmd` | `@14:ERR:code=unknown_cmd:2D\n` |

El parser rechaza tipos inválidos, longitudes inconsistentes, checksum corrupto
y tramas incompletas. También permite recuperar sincronismo cuando aparece ruido
antes de una trama válida o un nuevo `@` dentro de una trama parcial.

## Funcionamiento del firmware

Al iniciar, el firmware configura el reloj a 72 MHz, inicializa GPIO, UART,
actuadores, sensores simulados y arranca el scheduler de FreeRTOS.

Tareas principales:

- `uart_rx`: recibe bytes desde la cola cargada por la ISR de USART1.
- `parser`: consume bytes y entrega mensajes completos.
- `app`: ejecuta comandos y genera respuestas.
- `telemetry`: envía telemetría `DAT` cada 1000 ms y estado `STS` cada 5000 ms.
- `actuators`: aplica comandos sobre el LED de `PC13`.
- `uart_tx`: codifica mensajes y los transmite por UART.

Payloads principales:

- `DAT`: `temp=<valor>,seq=<contador>`.
- `STS`: `rx=<n>,ae=<n>,irq=<n>,pb=<n>,pm=<n>,pe=<n>,qd=<n>`.
- `ACK`: `pong=1` o `cmd=ok`.
- `ERR`: `code=unknown_cmd` o `code=unexpected_type`.

## Conexionado

| Pin Blue Pill | Conecta a | Función |
|---|---|---|
| `PA9` | RX del adaptador USB-Serial | USART1 TX |
| `PA10` | TX del adaptador USB-Serial | USART1 RX |
| `PC13` | LED integrado de la Blue Pill | Actuador de estado |
| `3.3V` | Alimentación de la placa | Alimentación |
| `GND` | GND del USB-Serial y ST-Link | Referencia común |
| `SWDIO` | SWDIO del ST-Link | Programación/debug |
| `SWCLK` | SWCLK del ST-Link | Programación/debug |

## Verificación funcional

Pruebas esperadas:

- El firmware compila sin errores con `make`.
- `make size` informa el uso de Flash/SRAM del binario `bin/main.elf`.
- La placa emite tramas `DAT` periódicas por UART.
- Cada 5 segundos se emite una trama `STS` con contadores.
- `@08:CMD:ping:52\n` responde con `ACK:pong=1`.
- `led=on`, `led=off` y `led=toggle` modifican el LED integrado en `PC13`.
- `status?` responde con contadores actualizados.
- Un comando desconocido responde `ERR:code=unknown_cmd`.
- Un mensaje con tipo inesperado responde `ERR:code=unexpected_type`.
- El parser se recupera ante basura antes de una trama válida.
- Una trama con checksum incorrecto no genera mensaje de aplicación.

## Evidencia incluida

```text
evidencia/
├── etapa1/
│   └── test_protocol.txt
├── etapa2/
│   └── test_parser.txt
└── etapa3/
    ├── Picocom.png
    ├── PyScriptOK.png
    └── make_size.txt
```

Además, el informe final se entrega en:

```text
informe/
├── Informe_TP5_Mariani-Bolanca.docx
└── Informe_TP5_Mariani-Bolanca.pdf
```

## Targets útiles del Makefile

| Comando | Descripción |
|---|---|
| `make` | Compila el firmware. |
| `make clean` | Borra `bin/`. |
| `make flash` | Programa la placa usando OpenOCD y ST-Link. |
| `make size` | Muestra uso de Flash/SRAM. |
| `make openocd` | Inicia OpenOCD para debug. |
| `make gdb` | Conecta `gdb-multiarch` a OpenOCD. |
| `make help` | Muestra la ayuda del Makefile. |

## Entorno utilizado

- WSL2 Ubuntu sobre Windows
- VSCode
- `usbipd-win` para adjuntar ST-Link y USB-Serial a WSL2
- `picocom` como monitor serie
- OpenOCD + ST-Link para programación
- `pyserial` para la prueba automatizada desde Python
