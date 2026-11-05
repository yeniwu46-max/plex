<script setup lang="ts">
import { computed, h, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  NAvatar,
  NBadge,
  NButton,
  NDropdown,
  NEmpty,
  NModal,
  NIcon,
  NPopover,
  type DropdownOption,
} from 'naive-ui'
import { ChevronDownOutline, ExitOutline, NotificationsOutline, RefreshOutline, RocketOutline } from '@vicons/ionicons5'
import { usePlexTour, type TourRole } from '../../composables/usePlexTour'
import { useAuthStore } from '../../stores/auth'
import { useThemeStore } from '../../stores/theme'
import { useNotificationStore } from '../../stores/notifications'
import { useTeacherNotificationStore } from '../../stores/teacherNotifications'
import PlexThemeSwitcher from '../shared/PlexThemeSwitcher.vue'
import PlexLocalSearch from '../search/PlexLocalSearch.vue'
import QuestionSearchPopover from '../search/QuestionSearchPopover.vue'
import TeacherPersonalProfileModal from '../teacher/TeacherPersonalProfileModal.vue'
import { useSearchScope } from '../../composables/useSearchScope'
import xiaoEComic from '../../assets/xiao-e-comic.svg'
import ProductLinks from '../products/ProductLinks.vue'
const productsShow = ref(false)

withDefaults(
  defineProps<{
    title: string
    subtitle: string
    placeholder?: string
    hideSearch?: boolean
  }>(),
  {
    placeholder: '搜索当前页面内容…',
    hideSearch: false,
  },
)

const search = defineModel<string>('search', { default: '' })

const emit = defineEmits<{
  searchSubmit: [query: string]
}>()

const scope = useSearchScope()

const auth = useAuthStore()
const themeStore = useThemeStore()
const isComicStudent = computed(() => isStudent.value && themeStore.isComic)
const studentNotifications = useNotificationStore()
const teacherNotifications = useTeacherNotificationStore()
const router = useRouter()
const showNotifications = ref(false)
const teacherProfileShow = ref(false)

const isStudent = computed(() => auth.profile?.role === 'student')
const isTeacher = computed(() => {
  const role = auth.profile?.role
  return role === 'teacher' || role === 'admin'
})

const displayName = computed(() => auth.profile?.real_name || auth.profile?.username || '张子轩')
const userLevel = computed(() => auth.profile?.level ?? 18)
const { startTour, resetTour } = usePlexTour()

const tourRoleForUser = computed<TourRole | null>(() => {
  const role = auth.profile?.role
  if (role === 'student') return 'student'
  if (role === 'teacher') return 'teacher'
  if (role === 'admin') return 'admin'
  return null
})

async function restartTourFromMenu() {
  const role = tourRoleForUser.value
  if (!role) return
  resetTour(role)
  await startTour(role)
}

const userOptions = computed<DropdownOption[]>(() => {
  const items: DropdownOption[] = []
  items.push({ label: '谱联产品', key: 'pulian-products' })
  if (isTeacher.value) {
    items.push({
      label: '个人信息',
      key: 'teacher-profile',
    })
    items.push({ type: 'divider', key: 'd0' })
  }
  if (isStudent.value) {
    items.push({
      label: '星港补给站',
      key: 'student-store',
      icon: () => h(RocketOutline),
    })
    items.push({ type: 'divider', key: 'd-store' })
  }
  if (tourRoleForUser.value) {
    items.push({
      label: '重新查看功能导览',
      key: 'restart-tour',
      icon: () => h(RefreshOutline),
    })
    items.push({ type: 'divider', key: 'd1' })
  }
  items.push({
    label: '退出登录',
    key: 'logout',
    icon: () => h(ExitOutline),
  })
  return items
})

const notificationItems = computed(() => {
  if (isStudent.value) return studentNotifications.items
  if (isTeacher.value) return teacherNotifications.items
  return []
})

const unreadCount = computed(() => {
  if (isStudent.value) return studentNotifications.unreadCount
  if (isTeacher.value) return teacherNotifications.unreadCount
  return 0
})

const showNotificationPanel = computed(() => isStudent.value || isTeacher.value)

function formatTime(iso: string) {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  return d.toLocaleString('zh-CN', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' })
}

function onNotificationOpen(show: boolean) {
  showNotifications.value = show
}

function markAllRead() {
  const id = auth.profile?.id
  if (!id) return
  if (isStudent.value) studentNotifications.markAllRead(id)
  else if (isTeacher.value) teacherNotifications.markAllRead(id)
}

function onNotificationClick(id: string) {
  const uid = auth.profile?.id
  if (!uid) return
  if (isStudent.value) studentNotifications.markRead(uid, id)
  else if (isTeacher.value) teacherNotifications.markRead(uid, id)
}

async function handleUserSelect(key: string) {
  if (key === 'student-store') {
    await router.push({ name: 'student-store' })
    return
  }
  if (key === 'teacher-profile') {
    teacherProfileShow.value = true
    return
  }
  if (key === 'pulian-products') {
    productsShow.value = true
    return
  }
  if (key === 'restart-tour') {
    await restartTourFromMenu()
    return
  }
  if (key !== 'logout') return
  studentNotifications.clearForLogout()
  teacherNotifications.clearForLogout()
  await auth.logout()
  await router.replace({ name: 'login' })
}

</script>

<template>
  <header class="plex-topbar" :class="{ 'plex-topbar--compact': hideSearch, 'plex-topbar--comic': isComicStudent }">
    <h1 class="plex-sr-only">{{ title }}</h1>

    <div v-if="!hideSearch" class="plex-topbar__search">
      <PlexLocalSearch
        v-model="search"
        :variant="scope"
        :placeholder="placeholder"
        @search-submit="emit('searchSubmit', $event)"
      />
      <QuestionSearchPopover
        v-if="scope === 'student'"
        :query="search"
        :visible="true"
      />
    </div>

    <div class="plex-topbar__userbar">
      <n-popover
        v-if="showNotificationPanel"
        trigger="click"
        placement="bottom-end"
        :show="showNotifications"
        class="plex-notif-popover"
        :class="{ 'plex-comic-notifications': isComicStudent }"
        @update:show="onNotificationOpen"
      >
        <template #trigger>
          <n-badge :value="unreadCount || undefined" :max="9" type="error" :offset="[-2, 4]">
            <button type="button" class="plex-topbar__icon-btn" aria-label="通知">
              <n-icon :component="NotificationsOutline" :size="25" />
            </button>
          </n-badge>
        </template>
        <div class="plex-notif-panel">
          <header class="plex-notif-panel__head">
            <strong>通知</strong>
            <n-button
              v-if="notificationItems.length"
              text
              size="tiny"
              type="primary"
              @click="markAllRead"
            >
              全部已读
            </n-button>
          </header>
          <ul v-if="notificationItems.length" class="plex-notif-panel__list">
            <li
              v-for="item in notificationItems"
              :key="item.id"
              class="plex-notif-item"
              :class="{ 'plex-notif-item--unread': !item.read }"
              @click="onNotificationClick(item.id)"
            >
              <div class="plex-notif-item__title">{{ item.title }}</div>
              <p class="plex-notif-item__body">{{ item.body }}</p>
              <time class="plex-notif-item__time">{{ formatTime(item.createdAt) }}</time>
            </li>
          </ul>
          <n-empty v-else size="small" description="暂无通知" class="plex-notif-panel__empty" />
        </div>
      </n-popover>
      <n-badge v-else dot type="success" :offset="[-1, 5]">
        <button type="button" class="plex-topbar__icon-btn" aria-label="通知">
          <n-icon :component="NotificationsOutline" :size="25" />
        </button>
      </n-badge>
      <plex-theme-switcher :allow-visual-style="isStudent" />
      <span class="plex-topbar__divider" />
      <n-dropdown
        trigger="click"
        :options="userOptions"
        :theme-overrides="isComicStudent ? {
          borderRadius: '12px', padding: '8px', color: 'var(--comic-panel)',
          optionTextColor: 'var(--comic-text)', optionTextColorHover: 'var(--comic-text)',
          optionColorHover: 'var(--comic-hover)',
          peers: { Popover: { boxShadow: '4px 4px 0 #07131f' } },
        } : undefined"
        @select="handleUserSelect"
      >
        <button type="button" class="plex-topbar__user" aria-label="打开个人信息菜单">
          <img v-if="isComicStudent" class="comic-topbar-mascot" :src="xiaoEComic" alt="" />
          <n-avatar v-else round :size="52" class="plex-topbar__avatar">
            <span class="plex-avatar-bot" aria-hidden="true">
              <span class="plex-avatar-bot__head" />
            </span>
          </n-avatar>
          <span class="plex-topbar__copy">
            <strong>{{ displayName }}</strong>
            <em>Lv.{{ userLevel }}</em>
          </span>
          <n-icon :component="ChevronDownOutline" :size="20" />
        </button>
      </n-dropdown>
    </div>
  </header>
  <TeacherPersonalProfileModal v-if="isTeacher" v-model:show="teacherProfileShow" />
  <n-modal v-model:show="productsShow" preset="card" title="谱联产品" :style="{width:'min(480px, calc(100vw - 32px))', maxHeight:'85dvh', overflowY:'auto'}">
    <ProductLinks current="plex" />
  </n-modal>
</template>

<style scoped>
.plex-topbar {
  position: relative;
  z-index: 3;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.65rem var(--plex-page-gutter-x) 0.35rem;
}

.plex-topbar--compact {
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 1rem 1.5rem;
}

.plex-topbar--compact .plex-topbar__heading {
  grid-column: 1;
  grid-row: 1;
  min-width: 0;
}

.plex-topbar--compact .plex-topbar__userbar {
  grid-column: 2;
  grid-row: 1;
  flex-shrink: 0;
}

.plex-topbar__heading h1 {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  min-width: 0;
  margin: 0;
  color: var(--plex-text);
  font-size: clamp(1.7rem, 2.2vw, 2.25rem);
  font-weight: 740;
  line-height: 1.1;
  white-space: normal;
  word-break: keep-all;
}

.plex-topbar__heading h1 span {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: #2efff1;
  box-shadow: 0 0 12px rgba(46, 255, 241, 0.85);
}

.plex-topbar__heading p {
  margin: 0.7rem 0 0;
  color: var(--plex-text-muted);
  font-size: 0.98rem;
}

/* PlexLocalSearch fills the topbar search slot via local-search.css */
.plex-topbar__search {
  flex: 1 1 300px;
  max-width: 540px;
  min-width: 0;
  position: relative;
}

.plex-topbar__userbar {
  margin-left: auto;
  justify-self: end;
  display: flex;
  align-items: center;
  gap: 1.3rem;
}

.plex-topbar__divider {
  width: 1px;
  height: 40px;
  background: var(--plex-border-subtle);
}

.plex-topbar__icon-btn {
  display: grid;
  width: 46px;
  height: 46px;
  place-items: center;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--plex-text);
  cursor: pointer;
}

.plex-topbar__user {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  border: 0;
  background: transparent;
  color: var(--plex-text);
  cursor: pointer;
}

.plex-topbar__avatar {
  border: 1px solid rgba(160, 211, 244, 0.26);
  background:
    radial-gradient(circle, rgba(82, 157, 255, 0.22), transparent 62%),
    #061827 !important;
  box-shadow:
    0 0 0 5px rgba(87, 139, 191, 0.1),
    0 0 18px rgba(37, 245, 238, 0.22);
}

.plex-avatar-bot {
  position: relative;
  display: grid;
  width: 31px;
  height: 24px;
  place-items: center;
}

.plex-avatar-bot__head {
  width: 28px;
  height: 20px;
  border-radius: 9px;
  background: #e9f3fb;
  box-shadow: inset 0 -8px #111926;
}

.plex-avatar-bot__head::before,
.plex-avatar-bot__head::after {
  position: absolute;
  top: 13px;
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: #36fff1;
  box-shadow: 0 0 7px rgba(54, 255, 241, 0.9);
  content: '';
}

.plex-avatar-bot__head::before {
  left: 9px;
}

.plex-avatar-bot__head::after {
  right: 9px;
}

.plex-topbar__copy {
  display: grid;
  gap: 0.2rem;
  text-align: left;
}

.plex-topbar__copy strong {
  font-size: 0.96rem;
}

.plex-topbar__copy em {
  width: fit-content;
  padding: 0.04rem 0.34rem;
  border-radius: 0.35rem;
  background: color-mix(in srgb, var(--plex-accent) 18%, transparent);
  color: var(--plex-accent-hover);
  font-size: 0.76rem;
  font-style: normal;
}

.plex-notif-panel {
  width: min(360px, 92vw);
  max-height: 420px;
  display: flex;
  flex-direction: column;
}

.plex-notif-panel__head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0.35rem 0.15rem 0.65rem;
  border-bottom: 1px solid var(--plex-border-subtle);
  color: var(--plex-text);
}

.plex-notif-panel__list {
  list-style: none;
  margin: 0;
  padding: 0.35rem 0 0;
  overflow-y: auto;
  max-height: 340px;
}

.plex-notif-item {
  padding: 0.65rem 0.5rem;
  border-radius: 0.45rem;
  cursor: pointer;
  transition: background 0.15s;
}

.plex-notif-item:hover {
  background: rgba(37, 245, 238, 0.06);
}

.plex-notif-item--unread {
  background: rgba(16, 240, 192, 0.08);
}

.plex-notif-item__title {
  color: var(--plex-text);
  font-size: 0.88rem;
  font-weight: 680;
}

.plex-notif-item__body {
  margin: 0.25rem 0 0;
  color: var(--plex-text-muted);
  font-size: 0.82rem;
  line-height: 1.5;
}

.plex-notif-item__time {
  display: block;
  margin-top: 0.35rem;
  color: var(--plex-text-muted);
  font-size: 0.72rem;
}

.plex-notif-panel__empty {
  padding: 1.5rem 0;
}

@media (max-width: 1280px) {
  .plex-topbar {
    grid-template-columns: 1fr;
    gap: 1rem;
  }

  .plex-topbar__userbar {
    justify-self: start;
  }
}

@media (max-width: 900px) {
  .plex-topbar {
    grid-template-columns: minmax(0, 1fr);
    padding: 0.5rem 1rem;
    flex-wrap: wrap;
    gap: 0.75rem;
  }

  .plex-topbar--compact {
    grid-template-columns: minmax(0, 1fr);
  }

  .plex-topbar--compact .plex-topbar__heading,
  .plex-topbar--compact .plex-topbar__userbar {
    grid-column: 1;
    grid-row: auto;
  }

  .plex-topbar__heading {
    min-width: 0;
  }

  .plex-topbar__heading h1 {
    font-size: 1.45rem;
    line-height: 1.2;
  }

  .plex-topbar__heading p {
    margin-top: 0.35rem;
    font-size: 0.86rem;
    line-height: 1.5;
  }

  .plex-topbar__userbar {
    justify-self: stretch;
    justify-content: flex-end;
    gap: 0.75rem;
    flex-wrap: wrap;
    padding-bottom: 0.2rem;
  }

  .plex-topbar__divider {
    display: none;
  }

  .plex-topbar__user {
    gap: 0.55rem;
  }

  .plex-topbar__avatar {
    --n-size: 42px !important;
  }

  .plex-topbar__icon-btn {
    width: 40px;
    height: 40px;
  }
}
</style>
