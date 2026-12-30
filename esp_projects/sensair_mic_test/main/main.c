/*
 * ESP-SensairShuttle microphone smoke test for ESP32-C5.
 *
 * Hardware mapping from ESP-SensairShuttle schematic:
 *   MIC connector -> onboard amplifier -> OPA_OUT -> GPIO6 / ADC1_CH5
 *
 * This project intentionally stays independent from the CSI/radar project.
 * Use it only to verify that the microphone path can capture voice activity.
 */

#include <inttypes.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "esp_adc/adc_continuous.h"
#include "esp_err.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "soc/soc_caps.h"

#define SENSAIR_MIC_ADC_UNIT            ADC_UNIT_1
#define SENSAIR_MIC_ADC_CONV_MODE       ADC_CONV_SINGLE_UNIT_1
#define SENSAIR_MIC_ADC_CHANNEL         ADC_CHANNEL_5   // GPIO6 on ESP32-C5
#define SENSAIR_MIC_ADC_ATTEN           ADC_ATTEN_DB_12
#define SENSAIR_MIC_ADC_BIT_WIDTH       SOC_ADC_DIGI_MAX_BITWIDTH

#define MIC_SAMPLE_RATE_HZ              16000
#define MIC_READ_LEN                    512
#define MIC_PRINT_INTERVAL_MS           250
#define MIC_BASELINE_SECONDS            2
#define MIC_SPEECH_DELTA_MIN            35.0f
#define MIC_SPEECH_RATIO                2.5f

static const char *TAG = "sensair_mic";
static TaskHandle_t s_task_handle;
static uint8_t s_adc_result[MIC_READ_LEN];
static adc_continuous_data_t s_parsed_data[MIC_READ_LEN / SOC_ADC_DIGI_RESULT_BYTES];

static bool IRAM_ATTR mic_conv_done_cb(adc_continuous_handle_t handle,
                                       const adc_continuous_evt_data_t *edata,
                                       void *user_data)
{
    BaseType_t must_yield = pdFALSE;
    vTaskNotifyGiveFromISR(s_task_handle, &must_yield);
    return must_yield == pdTRUE;
}

static void mic_adc_init(adc_continuous_handle_t *out_handle)
{
    adc_continuous_handle_t handle = NULL;
    adc_continuous_handle_cfg_t adc_config = {
        .max_store_buf_size = 2048,
        .conv_frame_size = MIC_READ_LEN,
    };
    ESP_ERROR_CHECK(adc_continuous_new_handle(&adc_config, &handle));

    adc_digi_pattern_config_t adc_pattern = {
        .atten = SENSAIR_MIC_ADC_ATTEN,
        .channel = SENSAIR_MIC_ADC_CHANNEL & 0x7,
        .unit = SENSAIR_MIC_ADC_UNIT,
        .bit_width = SENSAIR_MIC_ADC_BIT_WIDTH,
    };

    adc_continuous_config_t dig_cfg = {
        .sample_freq_hz = MIC_SAMPLE_RATE_HZ,
        .conv_mode = SENSAIR_MIC_ADC_CONV_MODE,
        .pattern_num = 1,
        .adc_pattern = &adc_pattern,
    };
    ESP_ERROR_CHECK(adc_continuous_config(handle, &dig_cfg));

    *out_handle = handle;
}

static void mic_test_task(void *arg)
{
    printf("\nMIC_TEST boot: ESP-SensairShuttle analog microphone test\n");
    printf("MIC_TEST input: GPIO6 / ADC1_CH5, sample_rate=%dHz\n", MIC_SAMPLE_RATE_HZ);
    printf("MIC_TEST first %d seconds are used as quiet baseline; keep quiet first.\n", MIC_BASELINE_SECONDS);

    uint32_t ret_num = 0;
    uint32_t parsed_count_total = 0;
    uint32_t print_sample_count = 0;
    int64_t sum = 0;
    int64_t sum_square = 0;
    uint32_t min_raw = UINT32_MAX;
    uint32_t max_raw = 0;
    float quiet_rms = 0.0f;
    uint32_t baseline_windows = 0;

    s_task_handle = xTaskGetCurrentTaskHandle();

    adc_continuous_handle_t handle = NULL;
    mic_adc_init(&handle);

    adc_continuous_evt_cbs_t cbs = {
        .on_conv_done = mic_conv_done_cb,
    };
    ESP_ERROR_CHECK(adc_continuous_register_event_callbacks(handle, &cbs, NULL));
    ESP_ERROR_CHECK(adc_continuous_start(handle));

    uint32_t last_print_ms = 0;

    while (1) {
        ulTaskNotifyTake(pdTRUE, portMAX_DELAY);

        while (adc_continuous_read(handle, s_adc_result, MIC_READ_LEN, &ret_num, 0) == ESP_OK) {
            memset(s_parsed_data, 0, sizeof(s_parsed_data));
            uint32_t parsed_samples = 0;
            esp_err_t parse_ret = adc_continuous_parse_data(handle, s_adc_result, ret_num, s_parsed_data, &parsed_samples);
            if (parse_ret != ESP_OK) {
                ESP_LOGW(TAG, "ADC parse failed: %s", esp_err_to_name(parse_ret));
                continue;
            }

            for (uint32_t i = 0; i < parsed_samples; i++) {
                if (!s_parsed_data[i].valid) {
                    continue;
                }

                int32_t raw = (int32_t)s_parsed_data[i].raw_data;
                sum += raw;
                sum_square += (int64_t)raw * raw;
                if ((uint32_t)raw < min_raw) {
                    min_raw = raw;
                }
                if ((uint32_t)raw > max_raw) {
                    max_raw = raw;
                }
                parsed_count_total++;
                print_sample_count++;
            }

            uint32_t now_ms = xTaskGetTickCount() * portTICK_PERIOD_MS;
            if (now_ms - last_print_ms < MIC_PRINT_INTERVAL_MS || print_sample_count == 0) {
                continue;
            }

            float mean = (float)sum / (float)print_sample_count;
            float raw_square_mean = (float)sum_square / (float)print_sample_count;
            float variance = raw_square_mean - mean * mean;
            if (variance < 0.0f) {
                variance = 0.0f;
            }
            float rms = sqrtf(variance);
            uint32_t p2p = max_raw >= min_raw ? max_raw - min_raw : 0;

            if (parsed_count_total < MIC_SAMPLE_RATE_HZ * MIC_BASELINE_SECONDS) {
                quiet_rms = (quiet_rms * baseline_windows + rms) / (baseline_windows + 1);
                baseline_windows++;
                printf("MIC_TEST calibrating rms=%.1f quiet_rms=%.1f raw_mean=%.1f p2p=%" PRIu32 "\n",
                       rms, quiet_rms, mean, p2p);
            } else {
                float threshold = quiet_rms * MIC_SPEECH_RATIO;
                if (threshold < quiet_rms + MIC_SPEECH_DELTA_MIN) {
                    threshold = quiet_rms + MIC_SPEECH_DELTA_MIN;
                }
                bool speech = rms > threshold;
                printf("MIC_TEST rms=%.1f threshold=%.1f speech=%d raw_mean=%.1f p2p=%" PRIu32 "\n",
                       rms, threshold, speech ? 1 : 0, mean, p2p);
            }

            last_print_ms = now_ms;
            print_sample_count = 0;
            sum = 0;
            sum_square = 0;
            min_raw = UINT32_MAX;
            max_raw = 0;
        }
    }
}

void app_main(void)
{
    xTaskCreate(mic_test_task, "mic_test", 8 * 1024, NULL, 5, NULL);
}
