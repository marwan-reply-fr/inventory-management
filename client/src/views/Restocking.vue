<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div class="card budget-card">
      <div class="budget-row">
        <label for="restock-budget" class="budget-label">{{ t('restocking.budget') }}</label>
        <span class="budget-value">{{ formatCurrency(budget) }}</span>
      </div>
      <input
        id="restock-budget"
        v-model.number="budget"
        type="range"
        min="0"
        max="100000"
        step="1000"
        class="budget-slider"
      />
      <div class="budget-scale">
        <span>{{ formatCurrency(0) }}</span>
        <span>{{ formatCurrency(100000) }}</span>
      </div>
    </div>

    <div v-if="placedOrder" class="success-banner">
      {{ t('restocking.orderPlaced', { orderNumber: placedOrder.order_number, date: placedOrder.expected_delivery }) }}
    </div>
    <div v-if="submitError" class="error">{{ submitError }}</div>

    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ recommendations.length }})</h3>
        <button
          type="button"
          class="place-order-btn"
          :disabled="!canPlaceOrder"
          @click="placeOrder"
        >
          {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
        </button>
      </div>

      <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
      <div v-else-if="loadError" class="error">{{ loadError }}</div>
      <div v-else-if="recommendations.length === 0" class="empty-state">{{ t('restocking.empty') }}</div>
      <div v-else class="table-container">
        <table class="restocking-table">
          <thead>
            <tr>
              <th>{{ t('restocking.table.sku') }}</th>
              <th>{{ t('restocking.table.name') }}</th>
              <th class="num">{{ t('restocking.table.onHand') }}</th>
              <th class="num">{{ t('restocking.table.forecastedDemand') }}</th>
              <th class="num">{{ t('restocking.table.shortfall') }}</th>
              <th class="num">{{ t('restocking.table.recommendedQuantity') }}</th>
              <th class="num">{{ t('restocking.table.unitCost') }}</th>
              <th class="num">{{ t('restocking.table.lineTotal') }}</th>
              <th class="num">{{ t('restocking.table.leadTime') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in recommendations" :key="item.sku">
              <td>{{ item.sku }}</td>
              <td>{{ translateProductName(item.name) }}</td>
              <td class="num">{{ item.quantity_on_hand }}</td>
              <td class="num">{{ item.forecasted_demand }}</td>
              <td class="num">{{ item.shortfall }}</td>
              <td class="num"><strong>{{ item.recommended_quantity }}</strong></td>
              <td class="num">{{ formatMoney(item.unit_cost) }}</td>
              <td class="num">{{ formatMoney(item.line_total) }}</td>
              <td class="num">{{ item.lead_time_days }}</td>
            </tr>
          </tbody>
          <tfoot>
            <tr class="total-row">
              <td colspan="7">{{ t('restocking.total') }}</td>
              <td class="num"><strong>{{ formatMoney(totalCost) }}</strong></td>
              <td></td>
            </tr>
          </tfoot>
        </table>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

const DEBOUNCE_MS = 300

export default {
  name: 'Restocking',
  setup() {
    const { t, translateProductName } = useI18n()

    const budget = ref(10000)
    const recommendations = ref([])
    const loading = ref(false)
    const loadError = ref(null)
    const submitting = ref(false)
    const submitError = ref(null)
    const placedOrder = ref(null)

    let debounceTimer = null
    let requestId = 0

    const totalCost = computed(() => {
      const sum = recommendations.value.reduce((acc, item) => acc + item.line_total, 0)
      return Math.round(sum * 100) / 100
    })

    const canPlaceOrder = computed(() => {
      return recommendations.value.length > 0 && !submitting.value && !loading.value
    })

    const formatMoney = (amount) => formatCurrencyWithDecimals(amount, 'USD', 2)

    const loadRecommendations = async () => {
      const currentRequest = ++requestId
      try {
        loading.value = true
        loadError.value = null
        const result = await api.getRestockingRecommendations(budget.value)
        // Ignore responses from superseded requests (slider moved again while in flight)
        if (currentRequest !== requestId) return
        recommendations.value = result
      } catch (err) {
        if (currentRequest !== requestId) return
        recommendations.value = []
        loadError.value = t('restocking.loadFailed')
        console.error('Failed to load restocking recommendations:', err)
      } finally {
        if (currentRequest === requestId) {
          loading.value = false
        }
      }
    }

    watch(budget, () => {
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(loadRecommendations, DEBOUNCE_MS)
    })

    const placeOrder = async () => {
      if (!canPlaceOrder.value) return
      try {
        submitting.value = true
        submitError.value = null
        placedOrder.value = null
        placedOrder.value = await api.createRestockingOrder({
          budget: budget.value,
          items: recommendations.value.map(r => ({ sku: r.sku, quantity: r.recommended_quantity }))
        })
      } catch (err) {
        // The server returns HTTP 400 with a human-readable detail for rejected orders
        const detail = err.response?.data?.detail
        submitError.value = typeof detail === 'string' ? detail : t('restocking.orderFailed')
        console.error('Failed to place restocking order:', err)
      } finally {
        submitting.value = false
      }
    }

    onMounted(loadRecommendations)

    onBeforeUnmount(() => {
      clearTimeout(debounceTimer)
    })

    return {
      t,
      translateProductName,
      budget,
      recommendations,
      loading,
      loadError,
      submitting,
      submitError,
      placedOrder,
      totalCost,
      canPlaceOrder,
      formatCurrency,
      formatMoney,
      placeOrder
    }
  }
}
</script>

<style scoped>
/* SKU is the first column; keep codes like "FLT-405" on one line instead of breaking at the hyphen. */
td:first-child {
  white-space: nowrap;
}

.budget-card {
  margin-bottom: var(--space-5);
}

.budget-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 0.75rem;
}

.budget-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.budget-value {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

.budget-slider {
  width: 100%;
  accent-color: #2563eb;
  cursor: pointer;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
  color: #64748b;
  margin-top: 0.375rem;
}

.success-banner {
  background: #d1fae5;
  border: 1px solid #a7f3d0;
  color: #065f46;
  padding: 1rem;
  border-radius: 8px;
  margin-bottom: 1.25rem;
  font-size: 0.938rem;
}

.card-header {
  gap: 1rem;
}

.place-order-btn {
  background: #2563eb;
  color: white;
  border: none;
  padding: 0.5rem 1.25rem;
  border-radius: 6px;
  font-size: 0.938rem;
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.2s ease;
}

.place-order-btn:hover:not(:disabled) {
  background: #1d4ed8;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  color: #64748b;
  cursor: not-allowed;
}

.empty-state {
  text-align: center;
  padding: 2rem;
  color: #64748b;
  font-size: 0.938rem;
}

.restocking-table {
  table-layout: auto;
}

.restocking-table th.num,
.restocking-table td.num {
  text-align: right;
  white-space: nowrap;
}

.total-row td {
  border-top: 2px solid #e2e8f0;
  font-weight: 600;
  color: #0f172a;
  background: #f8fafc;
}
</style>
