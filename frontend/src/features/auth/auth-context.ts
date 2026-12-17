import { createContext, useContext } from 'react'
import type { User } from '@/services/api/types'

export interface AuthContextValue {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<User>
  register: (
    displayName: string,
    email: string,
    password: string,
  ) => Promise<User>
  logout: () => Promise<void>
  deleteAccount: (password: string) => Promise<void>
  refresh: () => Promise<void>
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth doit être utilisé dans AuthProvider.')
  }
  return context
}
