export type PublicConfig = { app_env: string; dev_auto_prefill_password: boolean; dev_fixed_password: string; show_root_login_link?: boolean }

export function developmentPassword(config: PublicConfig): string {
  return import.meta.env.VITE_APP_ENV === 'development'
    && import.meta.env.VITE_DEV_AUTO_PREFILL_PASSWORD === 'true'
    && config.app_env === 'development'
    && config.dev_auto_prefill_password
    ? config.dev_fixed_password : ''
}

export function developmentRootLink(config: PublicConfig): boolean {
  return import.meta.env.VITE_APP_ENV === 'development'
    && import.meta.env.VITE_SHOW_ROOT_LOGIN_LINK === 'true'
    && config.app_env === 'development'
    && config.show_root_login_link === true
}
