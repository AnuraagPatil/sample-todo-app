'use client'

import { useCallback, useEffect, useMemo, useState } from 'react'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Checkbox } from '@/components/ui/checkbox'
import { Input } from '@/components/ui/input'
import { Badge } from '@/components/ui/badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select'
import { useToast } from '@/hooks/use-toast'
import { ListTodo, Plus, Trash2, Inbox, Loader2 } from 'lucide-react'

type Priority = 'low' | 'medium' | 'high'
type Filter = 'all' | 'pending' | 'done'

type Task = {
  id: string
  text: string
  priority: string
  done: boolean
  createdAt: string
}

const PRIORITY_META: Record<string, { label: string; badgeClass: string; order: number }> = {
  high: { label: 'High', badgeClass: 'bg-red-100 text-red-700 hover:bg-red-100', order: 0 },
  medium: { label: 'Medium', badgeClass: 'bg-amber-100 text-amber-700 hover:bg-amber-100', order: 1 },
  low: { label: 'Low', badgeClass: 'bg-stone-100 text-stone-600 hover:bg-stone-100', order: 2 },
}

const FILTERS: { value: Filter; label: string }[] = [
  { value: 'all', label: 'All' },
  { value: 'pending', label: 'Pending' },
  { value: 'done', label: 'Completed' },
]

export default function Home() {
  const { toast } = useToast()
  const [tasks, setTasks] = useState<Task[]>([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState<Filter>('all')
  const [newTask, setNewTask] = useState('')
  const [newPriority, setNewPriority] = useState<Priority>('medium')
  const [submitting, setSubmitting] = useState(false)
  const [clearing, setClearing] = useState(false)
  const [busyIds, setBusyIds] = useState<Set<string>>(new Set())

  const loadTasks = useCallback(async () => {
    try {
      const res = await fetch('/api/tasks')
      if (!res.ok) throw new Error('Failed to load tasks')
      const data = (await res.json()) as Task[]
      setTasks(data)
    } catch {
      toast({
        title: 'Could not load tasks',
        description: 'Please refresh the page and try again.',
        variant: 'destructive',
      })
    } finally {
      setLoading(false)
    }
  }, [toast])

  useEffect(() => {
    loadTasks()
  }, [loadTasks])

  const markBusy = (id: string, busy: boolean) => {
    setBusyIds(prev => {
      const next = new Set(prev)
      if (busy) next.add(id)
      else next.delete(id)
      return next
    })
  }

  const sortedTasks = useMemo(() => {
    return [...tasks].sort((a, b) => {
      if (a.done !== b.done) return a.done ? 1 : -1
      const pa = PRIORITY_META[a.priority]?.order ?? 3
      const pb = PRIORITY_META[b.priority]?.order ?? 3
      if (pa !== pb) return pa - pb
      return new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime()
    })
  }, [tasks])

  const visibleTasks = useMemo(() => {
    if (filter === 'pending') return sortedTasks.filter(t => !t.done)
    if (filter === 'done') return sortedTasks.filter(t => t.done)
    return sortedTasks
  }, [sortedTasks, filter])

  const pendingCount = tasks.filter(t => !t.done).length
  const doneCount = tasks.length - pendingCount

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault()
    const text = newTask.trim()
    if (!text) {
      toast({
        title: 'Type something first',
        description: 'Task description cannot be empty.',
        variant: 'destructive',
      })
      return
    }
    setSubmitting(true)
    try {
      const res = await fetch('/api/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text, priority: newPriority }),
      })
      if (!res.ok) {
        const data = await res.json().catch(() => null)
        throw new Error(data?.error ?? 'Failed to add task')
      }
      const task = (await res.json()) as Task
      setTasks(prev => [task, ...prev])
      setNewTask('')
      toast({ title: 'Task added', description: task.text })
    } catch (err) {
      toast({
        title: 'Could not add task',
        description: err instanceof Error ? err.message : 'Please try again.',
        variant: 'destructive',
      })
    } finally {
      setSubmitting(false)
    }
  }

  const handleToggle = async (task: Task) => {
    markBusy(task.id, true)
    setTasks(prev => prev.map(t => (t.id === task.id ? { ...t, done: !t.done } : t)))
    try {
      const res = await fetch(`/api/tasks/${task.id}`, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ done: !task.done }),
      })
      if (!res.ok) throw new Error()
      if (!task.done) {
        toast({ title: 'Task completed', description: task.text })
      }
    } catch {
      setTasks(prev => prev.map(t => (t.id === task.id ? { ...t, done: task.done } : t)))
      toast({
        title: 'Could not update task',
        description: 'Please try again.',
        variant: 'destructive',
      })
    } finally {
      markBusy(task.id, false)
    }
  }

  const handleDelete = async (task: Task) => {
    markBusy(task.id, true)
    setTasks(prev => prev.filter(t => t.id !== task.id))
    try {
      const res = await fetch(`/api/tasks/${task.id}`, { method: 'DELETE' })
      if (!res.ok) throw new Error()
      toast({ title: 'Task removed', description: task.text })
    } catch {
      loadTasks()
      toast({
        title: 'Could not remove task',
        description: 'Please try again.',
        variant: 'destructive',
      })
    } finally {
      markBusy(task.id, false)
    }
  }

  const handleClearCompleted = async () => {
    const doneTasks = tasks.filter(t => t.done)
    if (doneTasks.length === 0) return
    setClearing(true)
    try {
      await Promise.all(doneTasks.map(t => fetch(`/api/tasks/${t.id}`, { method: 'DELETE' })))
      setTasks(prev => prev.filter(t => !t.done))
      toast({
        title: 'Cleared completed tasks',
        description: `${doneTasks.length} task(s) removed.`,
      })
    } catch {
      toast({
        title: 'Could not clear tasks',
        description: 'Please try again.',
        variant: 'destructive',
      })
    } finally {
      setClearing(false)
    }
  }

  const emptyMessage =
    filter === 'done'
      ? 'No completed tasks yet.'
      : filter === 'pending'
        ? 'Nothing pending. Great job!'
        : 'No tasks yet. Add your first one above.'

  return (
    <div className="flex min-h-screen flex-col bg-stone-50">
      <main className="mx-auto w-full max-w-2xl flex-1 px-4 py-8 sm:py-12">
        <header className="mb-6 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-600 text-white shadow-sm">
            <ListTodo className="h-6 w-6" aria-hidden="true" />
          </div>
          <div>
            <h1 className="text-2xl font-bold tracking-tight text-stone-900">Task Manager</h1>
            <p className="text-sm text-stone-500">sample-todo-app &middot; web edition</p>
          </div>
        </header>

        <Card className="mb-6 border-stone-200 shadow-sm">
          <CardContent className="p-4 sm:p-5">
            <form onSubmit={handleAdd} className="flex flex-col gap-3 sm:flex-row">
              <div className="flex flex-1 gap-2">
                <Input
                  value={newTask}
                  onChange={e => setNewTask(e.target.value)}
                  placeholder="What needs to be done?"
                  maxLength={200}
                  aria-label="New task description"
                  className="h-10 flex-1 border-stone-200 bg-white"
                />
                <Select value={newPriority} onValueChange={value => setNewPriority(value as Priority)}>
                  <SelectTrigger aria-label="Task priority" className="h-10 w-[130px] border-stone-200 bg-white">
                    <SelectValue placeholder="Priority" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="high">High</SelectItem>
                    <SelectItem value="medium">Medium</SelectItem>
                    <SelectItem value="low">Low</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <Button
                type="submit"
                disabled={submitting}
                className="h-10 bg-emerald-600 px-5 text-white hover:bg-emerald-700 sm:min-w-[110px]"
              >
                {submitting ? (
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                ) : (
                  <Plus className="h-4 w-4" aria-hidden="true" />
                )}
                Add task
              </Button>
            </form>
          </CardContent>
        </Card>

        <div className="mb-4 flex items-center justify-between gap-2" role="group" aria-label="Filter tasks">
          <div className="flex flex-wrap gap-2">
            {FILTERS.map(f => (
              <button
                key={f.value}
                type="button"
                onClick={() => setFilter(f.value)}
                aria-pressed={filter === f.value}
                className={`h-9 rounded-full px-4 text-sm font-medium transition-colors ${
                  filter === f.value
                    ? 'bg-emerald-600 text-white shadow-sm'
                    : 'border border-stone-200 bg-white text-stone-600 hover:bg-stone-100'
                }`}
              >
                {f.label}
                {f.value === 'pending' && pendingCount > 0 ? ` (${pendingCount})` : ''}
                {f.value === 'done' && doneCount > 0 ? ` (${doneCount})` : ''}
              </button>
            ))}
          </div>
        </div>

        <Card className="border-stone-200 shadow-sm">
          <CardContent className="p-3 sm:p-4">
            {loading ? (
              <div className="space-y-2" aria-label="Loading tasks">
                {[1, 2, 3].map(i => (
                  <div key={i} className="flex items-center gap-3 rounded-lg border border-stone-100 bg-white p-3">
                    <div className="h-5 w-5 animate-pulse rounded bg-stone-200" />
                    <div className="h-4 flex-1 animate-pulse rounded bg-stone-200" />
                    <div className="h-5 w-16 animate-pulse rounded-full bg-stone-200" />
                  </div>
                ))}
              </div>
            ) : visibleTasks.length === 0 ? (
              <div className="flex flex-col items-center gap-2 py-10 text-center">
                <Inbox className="h-8 w-8 text-stone-300" aria-hidden="true" />
                <p className="text-sm text-stone-500">{emptyMessage}</p>
              </div>
            ) : (
              <ul className="max-h-[420px] space-y-2 overflow-y-auto pr-1 [&::-webkit-scrollbar-thumb]:rounded-full [&::-webkit-scrollbar-thumb]:bg-stone-300 [&::-webkit-scrollbar-track]:bg-transparent [&::-webkit-scrollbar]:w-1.5">
                {visibleTasks.map(task => {
                  const meta = PRIORITY_META[task.priority] ?? PRIORITY_META.low
                  const busy = busyIds.has(task.id)
                  return (
                    <li
                      key={task.id}
                      className={`flex items-center gap-3 rounded-lg border border-stone-100 bg-white p-3 transition-opacity animate-in fade-in slide-in-from-top-1 ${
                        task.done ? 'opacity-70' : 'hover:bg-stone-50'
                      }`}
                    >
                      <Checkbox
                        checked={task.done}
                        onCheckedChange={() => handleToggle(task)}
                        onClick={e => e.stopPropagation()}
                        disabled={busy}
                        className="h-5 w-5 border-stone-300 data-[state=checked]:border-emerald-600 data-[state=checked]:bg-emerald-600"
                        aria-label={`Mark "${task.text}" as ${task.done ? 'pending' : 'done'}`}
                      />
                      <button
                        type="button"
                        onClick={() => handleToggle(task)}
                        className="min-w-0 flex-1 text-left text-sm leading-relaxed"
                        aria-label={`Toggle task: ${task.text}`}
                      >
                        <span className={task.done ? 'text-stone-400 line-through' : 'text-stone-800'}>
                          {task.text}
                        </span>
                      </button>
                      <Badge className={`${meta.badgeClass} shrink-0 rounded-full border-transparent px-2.5 text-xs font-medium`}>
                        {meta.label}
                      </Badge>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => handleDelete(task)}
                        disabled={busy}
                        aria-label={`Delete task: ${task.text}`}
                        className="h-8 w-8 shrink-0 text-stone-400 hover:bg-red-50 hover:text-red-600"
                      >
                        <Trash2 className="h-4 w-4" aria-hidden="true" />
                      </Button>
                    </li>
                  )
                })}
              </ul>
            )}
          </CardContent>
        </Card>
      </main>

      <footer className="mt-auto border-t border-stone-200 bg-white">
        <div className="mx-auto flex w-full max-w-2xl items-center justify-between gap-3 px-4 py-4 pb-[max(1rem,env(safe-area-inset-bottom))] text-sm text-stone-500">
          <p aria-live="polite">
            {pendingCount} pending &middot; {doneCount} completed
          </p>
          {doneCount > 0 && (
            <Button
              variant="outline"
              size="sm"
              onClick={handleClearCompleted}
              disabled={clearing}
              className="h-9 border-stone-200 text-stone-600 hover:bg-red-50 hover:text-red-600"
            >
              {clearing ? (
                <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              ) : (
                <Trash2 className="h-4 w-4" aria-hidden="true" />
              )}
              Clear completed
            </Button>
          )}
        </div>
      </footer>
    </div>
  )
}
