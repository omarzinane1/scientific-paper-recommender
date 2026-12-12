import { useCallback, useEffect, useState } from 'react'

interface AsyncState<T> {
  data: T | null
  error: Error | null
  key: string | null
}

/**
 * Petit chargeur asynchrone. `load` doit être stable (useCallback) et `key`
 * identifie la ressource : changer la clé repasse en état de chargement.
 */
export function useAsync<T>(load: () => Promise<T>, key: string) {
  const [state, setState] = useState<AsyncState<T>>({
    data: null,
    error: null,
    key: null,
  })
  const [tick, setTick] = useState(0)

  useEffect(() => {
    let active = true

    load().then(
      (data) => {
        if (active) setState({ data, error: null, key })
      },
      (error: unknown) => {
        if (!active) return
        setState({
          data: null,
          error: error instanceof Error ? error : new Error('Erreur inconnue.'),
          key,
        })
      },
    )

    return () => {
      active = false
    }
  }, [load, key, tick])

  const current = state.key === key

  return {
    data: current ? state.data : null,
    loading: !current,
    error: current ? state.error : null,
    refetch: useCallback(() => setTick((value) => value + 1), []),
  }
}
