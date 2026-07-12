#include <stdio.h>
#include <string.h>

#include "driver/gpio.h"
#include "driver/uart.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define RADAR_UART_NUM UART_NUM_1
#define RADAR_UART_BAUD_RATE 256000
#define RADAR_UART_RX_PIN GPIO_NUM_4
#define RADAR_UART_TX_PIN UART_PIN_NO_CHANGE
#define RADAR_UART_BUF_SIZE 1024

static const char *TAG = "RADAR_UART";

static void radar_uart_init(void)
{
    const uart_config_t uart_config = {
        .baud_rate = RADAR_UART_BAUD_RATE,
        .data_bits = UART_DATA_8_BITS,
        .parity = UART_PARITY_DISABLE,
        .stop_bits = UART_STOP_BITS_1,
        .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT,
    };

    ESP_ERROR_CHECK(uart_driver_install(
        RADAR_UART_NUM,
        RADAR_UART_BUF_SIZE * 2,
        0,
        0,
        NULL,
        0));
    ESP_ERROR_CHECK(uart_param_config(RADAR_UART_NUM, &uart_config));
    ESP_ERROR_CHECK(uart_set_pin(
        RADAR_UART_NUM,
        RADAR_UART_TX_PIN,
        RADAR_UART_RX_PIN,
        UART_PIN_NO_CHANGE,
        UART_PIN_NO_CHANGE));

    ESP_LOGI(TAG, "LD2410D UART initialized");
    ESP_LOGI(TAG, "Connect LD2410D TX -> ESP32-C5 GPIO%d, GND -> GND, VCC -> 5V", RADAR_UART_RX_PIN);
    ESP_LOGI(TAG, "Baud rate: %d", RADAR_UART_BAUD_RATE);
}

void app_main(void)
{
    uint8_t data[128];

    ESP_LOGI(TAG, "Radar UART raw dump test started");
    radar_uart_init();

    while (1) {
        int len = uart_read_bytes(RADAR_UART_NUM, data, sizeof(data), pdMS_TO_TICKS(500));
        if (len > 0) {
            ESP_LOGI(TAG, "RX %d bytes", len);
            ESP_LOG_BUFFER_HEX(TAG, data, len);
        } else {
            ESP_LOGW(TAG, "No radar bytes. Check VCC/GND/TX->GPIO%d and baud rate.", RADAR_UART_RX_PIN);
        }

        vTaskDelay(pdMS_TO_TICKS(500));
    }
}
