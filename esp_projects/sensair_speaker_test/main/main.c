/*
 * ESP-SensairShuttle speaker smoke test for ESP32-C5.
 *
 * Hardware mapping from ESP-SensairShuttle schematic:
 *   PA_CTL -> GPIO1  : speaker power amplifier enable
 *   PDM_P  -> GPIO7  : PDM positive output
 *   PDM_N  -> GPIO8  : PDM negative output
 *
 * This project intentionally stays independent from the CSI/radar project.
 * Use it only to verify that the speaker hardware path can make sound.
 */

#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

#include "driver/gpio.h"
#include "driver/i2s_pdm.h"
#include "esp_check.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define SENSAIR_PA_CTL_GPIO     GPIO_NUM_1
#define SENSAIR_PDM_P_GPIO      GPIO_NUM_7
#define SENSAIR_PDM_N_GPIO      GPIO_NUM_8

#define SAMPLE_RATE_HZ          16000
#define TONE_CHUNK_MS           80
#define TONE_AMPLITUDE          7000.0f
#define PI_F                    3.14159265358979323846f

static const char *TAG = "sensair_speaker";
static i2s_chan_handle_t s_tx_chan;

static void speaker_pa_enable(bool enable)
{
    gpio_config_t io_conf = {
        .pin_bit_mask = 1ULL << SENSAIR_PA_CTL_GPIO,
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    ESP_ERROR_CHECK(gpio_config(&io_conf));
    gpio_set_level(SENSAIR_PA_CTL_GPIO, enable ? 1 : 0);
}

static void speaker_i2s_init(void)
{
    i2s_chan_config_t chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_AUTO, I2S_ROLE_MASTER);
    chan_cfg.auto_clear = true;
    ESP_ERROR_CHECK(i2s_new_channel(&chan_cfg, &s_tx_chan, NULL));

    i2s_pdm_tx_config_t pdm_tx_cfg = {
        .clk_cfg = I2S_PDM_TX_CLK_DAC_DEFAULT_CONFIG(SAMPLE_RATE_HZ),
        .slot_cfg = I2S_PDM_TX_SLOT_DAC_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO),
        .gpio_cfg = {
            .clk = I2S_GPIO_UNUSED,
            .dout = SENSAIR_PDM_P_GPIO,
            .dout2 = SENSAIR_PDM_N_GPIO,
            .invert_flags = {
                .clk_inv = false,
            },
        },
    };

    ESP_ERROR_CHECK(i2s_channel_init_pdm_tx_mode(s_tx_chan, &pdm_tx_cfg));
    ESP_ERROR_CHECK(i2s_channel_enable(s_tx_chan));
}

static void speaker_write_silence(uint32_t duration_ms)
{
    const size_t frames = SAMPLE_RATE_HZ * TONE_CHUNK_MS / 1000;
    int16_t *samples = calloc(frames * 2, sizeof(int16_t));
    if (!samples) {
        ESP_LOGE(TAG, "No memory for silence buffer");
        return;
    }

    uint32_t loops = duration_ms / TONE_CHUNK_MS;
    if (loops == 0) {
        loops = 1;
    }

    for (uint32_t i = 0; i < loops; i++) {
        size_t bytes_written = 0;
        ESP_ERROR_CHECK(i2s_channel_write(s_tx_chan,
                                          samples,
                                          frames * 2 * sizeof(int16_t),
                                          &bytes_written,
                                          pdMS_TO_TICKS(1000)));
    }

    free(samples);
}

static void speaker_play_tone(uint32_t freq_hz, uint32_t duration_ms)
{
    const size_t frames = SAMPLE_RATE_HZ * TONE_CHUNK_MS / 1000;
    int16_t *samples = calloc(frames * 2, sizeof(int16_t));
    if (!samples) {
        ESP_LOGE(TAG, "No memory for tone buffer");
        return;
    }

    float phase = 0.0f;
    const float phase_step = 2.0f * PI_F * (float)freq_hz / (float)SAMPLE_RATE_HZ;
    uint32_t loops = duration_ms / TONE_CHUNK_MS;
    if (loops == 0) {
        loops = 1;
    }

    for (uint32_t loop = 0; loop < loops; loop++) {
        for (size_t i = 0; i < frames; i++) {
            int16_t value = (int16_t)(sinf(phase) * TONE_AMPLITUDE);
            samples[i * 2] = value;
            samples[i * 2 + 1] = (int16_t)-value;

            phase += phase_step;
            if (phase >= 2.0f * PI_F) {
                phase -= 2.0f * PI_F;
            }
        }

        size_t bytes_written = 0;
        ESP_ERROR_CHECK(i2s_channel_write(s_tx_chan,
                                          samples,
                                          frames * 2 * sizeof(int16_t),
                                          &bytes_written,
                                          pdMS_TO_TICKS(1000)));
    }

    free(samples);
}

void app_main(void)
{
    printf("\nSPEAKER_TEST boot: ESP-SensairShuttle PDM speaker test\n");
    printf("SPEAKER_TEST pins: PA_CTL=GPIO1 PDM_P=GPIO7 PDM_N=GPIO8\n");

    speaker_pa_enable(true);
    vTaskDelay(pdMS_TO_TICKS(120));
    speaker_i2s_init();

    while (1) {
        printf("SPEAKER_TEST playing: 880Hz, 660Hz, 880Hz\n");
        speaker_play_tone(880, 240);
        speaker_write_silence(120);
        speaker_play_tone(660, 240);
        speaker_write_silence(120);
        speaker_play_tone(880, 420);
        speaker_write_silence(2500);
    }
}
