# Pendientes del proyecto

Estado: el puente de software admite cuatro mandos Bluetooth y existe un mapa
propuesto de cuatro líneas Joybus. El hardware sigue en fase de diseño: no hay
esquemas capturados, layout de PCB ni verificación en una Wii Mini real. No
fabricar ni soldar basándose solo en las asignaciones de este repositorio.

## Bloqueantes de hardware

- [ ] Inspeccionar una Wii Mini real, anotar la revisión de placa (`RVO-CPU-01`
  u otra), tomar fotos dimensionadas y confirmar orientación de los conectores.
- [ ] Identificar las señales Joybus 1–4 en esa revisión. P1/P4 tienen pads
  documentados; identificar P2/P3 junto a la GPU y comprobar cada punto con
  continuidad. No asumir que una coordenada de otra revisión es equivalente.
- [ ] Revisar el mapa propuesto en
  [`hardware/qsb/joybus-four-port-map.csv`](hardware/qsb/joybus-four-port-map.csv):
  GPIO28–31 → puertos 1–4; FFC-2 → pines 13, 21, 22 y 14. Confirmar que no hay
  conflictos con el RP2350B, el flex ni otras señales.
- [ ] Elegir el conector FFC-2 de 24 circuitos, orientación de contactos,
  cable y footprint compatibles; actualizar el BOM, que todavía lista el
  conector anterior de 20 pines.
- [ ] Capturar el esquemático y el layout reales del QSB para las cuatro rutas,
  pull-ups, resistencias serie, protección ESD, tierras y puntos de prueba.
  El directorio `hardware/qsb/` actualmente solo contiene documentación.
- [ ] Fabricar primero un QSB de prueba; medir continuidad, cortos, niveles
  lógicos y comportamiento open-drain con fuente limitada y analizador lógico
  antes de conectarlo a la consola.

## PCB principal y alimentación

- [ ] Reemplazar los placeholders KiCad por esquemas completos de alimentación,
  RP2350B/HDMI/Joybus, USB/almacenamiento y control térmico.
- [ ] Seleccionar MPN, footprints y valores para todos los componentes; completar
  el BOM con pasivos y protecciones. Ejecutar ERC, layout de cuatro capas y DRC.
- [ ] Congelar el pinout del RP2350B. El perfil
  [`firmware/rp2350/rp2350b-four-port.cmake`](firmware/rp2350/rp2350b-four-port.cmake)
  fija GPIO28–31 para Joybus y GPIO32–35 para SPI, pero no define la placa SDK,
  el flash, reset ni el resto de la configuración eléctrica.
- [ ] Crear/validar el perfil de placa Pico SDK final y compilar el firmware con
  Pico SDK 2.x; el perfil actual no se ha compilado en este entorno.
- [ ] Calcular el presupuesto simultáneo de 12 V, 5,1 V y 3,3 V, pérdidas,
  transitorios y margen térmico; medir negociación PD, ripple, arranque e
  inrush con cargas reales.
- [ ] Completar y probar la tabla de estados del hub/mux USB: exclusión de hosts,
  secuencia de cambio de rol, reset, protección contra back-power y respuesta a
  fallos. Validar también que el botón físico no pueda causar un cambio inseguro.
- [ ] Resolver la revisión soportada de Wii Mini y las dimensiones mecánicas;
  verificar alineación, conectores, disipación, HDMI, ventilador y acceso a
  botones antes de ordenar la PCB de producción.

## Etapa 1 — Raspberry Pi Zero 2 W

- [ ] Configurar el USB gadget de red y comprobar en una Wii Mini que su driver
  realmente reconoce el dispositivo y transfiere datos como AX88772. Enumerar
  como CDC-ECM/RNDIS no demuestra esa compatibilidad.
- [ ] Aplicar y probar en una Pi real la configuración de red USB↔Wi-Fi/NAT,
  incluyendo direcciones, DHCP/rutas, reconexión y acceso desde la Wii. No
  habilitar bridge L2 hasta verificar soporte del cliente Wi-Fi y del AP.
- [ ] Implementar montaje/desmontaje del almacenamiento con detección real del
  mux, modo USB, estado de la Wii y estado del disco; fallar de forma segura si
  una señal es ausente, antigua o contradictoria.
- [ ] Añadir SFTP autenticado y restringido al volumen de usuario; evaluar Samba
  solo si se necesita y limitarlo a la red confiable.
- [ ] Implementar rootfs de solo lectura con overlay volátil y rutas persistentes
  explícitas. Probar reinicios, pérdida de energía, logs y actualización/rollback
  sin corromper el sistema base.
- [ ] Verificar en la Pi el montaje seguro, integridad de archivos, transferencia
  SFTP, arranque de servicios y funcionamiento del contenedor ARM; el preflight
  actual solo diagnostica y la configuración NAT requiere ejecución en el host.
- [ ] Probar cuatro mandos Bluetooth simultáneos, mappings SDL, desconexión,
  reconexión, estado obsoleto y latencia SPI en la Pi real.

## Etapa 2 — firmware, Joybus y vídeo

- [ ] Compilar los targets RP2350 y verificar la configuración final de pines,
  SPI y flash; correr las pruebas host no sustituye la compilación Pico.
- [ ] Medir SPI y las cuatro líneas Joybus con analizador lógico: niveles,
  pull-ups, tiempos, comandos probe/origin/poll, respuestas independientes,
  recuperación de errores, pérdida de paquetes y latencia.
- [ ] Probar cada puerto y los cuatro a la vez en una Wii Mini real; confirmar
  que la consola detecta cada mando y que los controles son independientes.
- [ ] Completar la cobertura de comandos/reportes Joybus que requiera la consola
  y los juegos; hoy el firmware implementa probe, origin y poll modo 3.
- [ ] Compilar y probar `wii_hstx_colorbar` con salida 480p estable en varios
  monitores y validar integridad eléctrica de HDMI/HSTX.
- [ ] Implementar captura AVE de YCbCr/I2S y sincronización/genlock; medir
  estabilidad de sync, audio, latencia y compatibilidad con pantalla.

## Etapa 5 — integración y controles

- [ ] Implementar el adaptador de hardware para señales de alimentación, mux y
  almacenamiento; mantener las decisiones fail-closed de `storage_policy.py`.
- [ ] Añadir control remoto de power/reset solo después de confirmar pines,
  polaridad, duración de pulsos y aislamiento en la placa real.
- [ ] Implementar lectura TMP102, curva de ventilador acotada, RPM/tachómetro y
  respuesta segura ante sensor ausente o fallo del ventilador.
- [ ] Probar cambios repetidos de modo USB, Wii encendida/apagada, fallo de
  desmontaje, señales obsoletas, pulsación física y corte de energía sin pérdida
  ni corrupción del almacenamiento.
- [ ] Añadir SWD/OpenOCD y reset del hub solo después de validar cableado y
  comportamiento eléctrico.

## Documentación y cierre

- [ ] Actualizar el README raíz, que aún indica “2x GameCube ports”, y
  `software/pi-zero/design.md`, que todavía describe solo las rutas P1/P4.
- [ ] Sincronizar la especificación, BOM y mapas de pines con los esquemas
  medidos; distinguir claramente lo verificado de lo propuesto.
- [ ] Publicar instrucciones de montaje, pinout por revisión, pruebas de
  aceptación, archivos de fabricación y advertencias de seguridad cuando ERC,
  DRC y pruebas de banco estén completos.

## Fuera del diseño Bluetooth actual

- [ ] No se incluyen sockets GameCube cableados ni alimentación de vibración. Si
  se quieren mandos físicos además de Bluetooth, diseñar una interfaz host
  Joybus y su selección/multiplexación como una función separada; no conectar
  sockets directamente a las GPIO que actualmente emulan mandos.
