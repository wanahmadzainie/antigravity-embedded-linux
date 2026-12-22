# Linux Kernel Driver Subsystem Quick Reference

Use this table to locate canonical frameworks and in-tree documentation before
implementing or porting a driver in any subsystem. Always verify exact API
signatures against the target kernel's `include/linux/` headers.

| Subsystem / Bus | Canonical Registration & Core APIs | Key Kernel Docs (`Documentation/`) |
| :--- | :--- | :--- |
| **Platform / MMIO** | `module_platform_driver()`, `devm_platform_ioremap_resource()`, `device_get_match_data()` | `driver-api/driver-model/platform.rst` |
| **PCI / PCIe** | `module_pci_driver()`, `pcim_enable_device()`, `pcim_iomap_region()`, `pci_alloc_irq_vectors()` | `PCI/pci.rst` |
| **USB** | `module_usb_driver()`, `usb_alloc_urb()`, `usb_submit_urb()`, `usb_kill_urb()` | `driver-api/usb/writing_usb_driver.rst` |
| **I2C** | `module_i2c_driver()`, `devm_regmap_init_i2c()`, `i2c_smbus_*` | `i2c/writing-clients.rst` |
| **SPI** | `module_spi_driver()`, `devm_regmap_init_spi()`, `spi_sync_transfer()` | `spi/spi-summary.rst` |
| **UART / Serial** | `uart_register_driver()`, `uart_add_one_port()`, `serial8250_*`, `termios` / `rs485_config` | `driver-api/serial/driver.rst` |
| **GPIO / Pinctrl** | `devm_gpiochip_add_data()`, `devm_gpio_regmap_register()`, `devm_pinctrl_register()` | `driver-api/gpio/driver.rst`, `driver-api/pin-control.rst` |
| **IIO (ADC/Sensors)** | `devm_iio_device_alloc()`, `devm_iio_device_register()`, triggered buffers | `driver-api/iio/index.rst` |
| **hwmon** | `devm_hwmon_device_register_with_info()`, `hwmon_chip_info` | `hwmon/hwmon-kernel-api.rst` |
| **Netdev / MDIO** | `devm_alloc_etherdev()`, `devm_register_netdev()` (or `register_netdev()`/`unregister_netdev()`), `phylink` / `phy_connect()`, NAPI | `networking/netdevices.rst`, `networking/phy.rst` |
| **Watchdog / RTC / PWM** | `devm_watchdog_register_device()`, `devm_rtc_allocate_device()` + `devm_rtc_register_device()`, `devm_pwmchip_alloc()` + `devm_pwmchip_add()` | `watchdog/watchdog-kernel-api.rst`, `admin-guide/rtc.rst`, `driver-api/pwm.rst` |
| **Input** | `devm_input_allocate_device()`, `input_register_device()`, `input_report_*` | `input/input-programming.rst` |
| **Char / Misc** | `misc_register()`, `cdev_init()` + `cdev_device_add()`, `unlocked_ioctl` + `compat_ioctl` | `driver-api/basics.rst`, `userspace-api/ioctl/ioctl-number.rst` |
| **DMA Engine** | `dma_async_device_register()`, `dmaengine_prep_slave_sg()`, `virt-dma` | `driver-api/dmaengine/provider.rst` |
