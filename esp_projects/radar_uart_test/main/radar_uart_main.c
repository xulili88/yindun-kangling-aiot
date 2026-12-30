#include "driver/gpio.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define RADAR_OUT_PIN GPIO_NUM_4

static const char *TAG = "RADAR_GPIO";

static void radar_gpio_init(void)
{
    gpio_config_t io_conf = {
        .pin_bit_mask = 1ULL << RADAR_OUT_PIN,
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };

    ESP_ERROR_CHECK(gpio_config(&io_conf));

    ESP_LOGI(TAG, "LD2410D OUT GPIO test started");
    ESP_LOGI(TAG, "Connect LD2410D OUT -> 1K -> ESP32-C5 GPIO%d", RADAR_OUT_PIN);
    ESP_LOGI(TAG, "Connect ESP32-C5 GPIO%d -> 2K -> GND if using 5V-safe divider", RADAR_OUT_PIN);
    ESP_LOGI(TAG, "Make sure LD2410D GND, USB-TTL GND, and ESP32-C5 GND are connected together");
}

void app_main(void)
{
    int last_level = -1;

    radar_gpio_init();

    while (1) {
        int level = gpio_get_level(RADAR_OUT_PIN);

        if (level != last_level) {
            ESP_LOGI(TAG, "GPIO%d=%d radar_presence=%s",
                     RADAR_OUT_PIN,
                     level,
                     level ? "YES" : "NO");
            last_level = level;
        }

        vTaskDelay(pdMS_TO_TICKS(500));
    }
}
