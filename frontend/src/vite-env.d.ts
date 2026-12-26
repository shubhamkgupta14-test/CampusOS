/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL: string
  readonly VITE_APP_ENV: string
  readonly VITE_DEV_AUTO_PREFILL_PASSWORD: string
  readonly VITE_DEV_FIXED_PASSWORD: string
  readonly VITE_SHOW_ROOT_LOGIN_LINK: string
}
