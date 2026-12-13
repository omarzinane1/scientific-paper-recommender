import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { api } from '@/services/api'
import type { User } from '@/services/api/types'
import { AuthContext, type AuthContextValue } from './auth-context'

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true

    api.auth.me().then(
      (nextUser) => {
        if (!active) return
        setUser(nextUser)
        setLoading(false)
      },
      () => {
        if (!active) return
        setUser(null)
        setLoading(false)
      },
    )

    return () => {
      active = false
    }
  }, [])

  const refresh = useCallback(async () => {
    setLoading(true)
    try {
      setUser(await api.auth.me())
    } finally {
      setLoading(false)
    }
  }, [])

  const login = useCallback(async (email: string, password: string) => {
    const nextUser = await api.auth.login(email, password)
    setUser(nextUser)
    return nextUser
  }, [])

  const register = useCallback(
    async (displayName: string, email: string, password: string) => {
      const nextUser = await api.auth.register(displayName, email, password)
      setUser(nextUser)
      return nextUser
    },
    [],
  )

  const logout = useCallback(async () => {
    await api.auth.logout()
    setUser(null)
  }, [])

  const deleteAccount = useCallback(async (password: string) => {
    await api.auth.deleteAccount(password)
    setUser(null)
  }, [])

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      loading,
      login,
      register,
      logout,
      deleteAccount,
      refresh,
    }),
    [user, loading, login, register, logout, deleteAccount, refresh],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
