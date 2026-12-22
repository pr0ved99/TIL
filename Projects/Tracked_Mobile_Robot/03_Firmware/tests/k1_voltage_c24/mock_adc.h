/* Native fixture only. The two callbacks, scheduler and monitor are production code. */
#define __ALIGNED(n)
#define VREFINT_CAL_VREF 3300UL
#define VREFINT_CAL_ADDR (&cal)
#define DMA_SxCR_EN 1U
#define HAL_ADC_ERROR_NONE 0U
#define ADC_FLAG_OVR 32U
static uint16_t cal = 1508;
typedef struct { uint32_t CR, NDTR; } FakeStream;
typedef struct { FakeStream *Instance; } FakeDma;
typedef struct { FakeDma *DMA_Handle; } ADC_HandleTypeDef;
static FakeStream stream;
static FakeDma dma = {&stream};
static ADC_HandleTypeDef hadc1 = {&dma};
static TIM_HandleTypeDef htim2;
static unsigned starts, stops, counter_reads;
static uint16_t *samples;

void HAL_ADC_ConvCpltCallback(ADC_HandleTypeDef *);
static uint32_t mock_remaining(void)
{
    ++counter_reads;
    if (counter_reads == 2 && CASE("irq_during_read")) HAL_ADC_ConvCpltCallback(&hadc1);
    if (counter_reads == 2 && CASE("overwrite")) stream.NDTR = 2800;
    return stream.NDTR;
}

#define __HAL_DMA_GET_COUNTER(d) mock_remaining()
#define HAL_ADC_GetError(a) (CASE("adc_error") && step == 105)
#define __HAL_ADC_GET_FLAG(a,f) (CASE("overrun") && counter_reads == 1)

static HAL_StatusTypeDef HAL_ADC_Start_DMA(ADC_HandleTypeDef *a, uint32_t *buffer, uint32_t n)
{
    assert(!running && a == &hadc1 && n == 2800 && !starts);
    ++starts;
    if (CASE("adc_start")) return HAL_ERROR;
    samples = (uint16_t *)buffer;
    stream.CR = DMA_SxCR_EN;
    stream.NDTR = n;
    return HAL_OK;
}

static HAL_StatusTypeDef HAL_TIM_Base_Start(TIM_HandleTypeDef *timer)
{
    assert(!running && timer == &htim2 && starts == 1 && samples);
    return CASE("timer_start") ? HAL_ERROR : HAL_OK;
}

static HAL_StatusTypeDef HAL_TIM_Base_Stop(TIM_HandleTypeDef *timer)
{
    assert(timer == &htim2 && !stops);
    ++stops;
    return HAL_OK;
}
