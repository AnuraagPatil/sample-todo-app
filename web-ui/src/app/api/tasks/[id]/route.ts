import { NextRequest, NextResponse } from 'next/server'
import { db } from '@/lib/db'

const PRIORITIES = ['low', 'medium', 'high']

type RouteContext = { params: Promise<{ id: string }> }

export async function PATCH(
  request: NextRequest,
  { params }: RouteContext
) {
  try {
    const { id } = await params
    const body = await request.json()

    const data: { done?: boolean; text?: string; priority?: string } = {}
    if (typeof body?.done === 'boolean') data.done = body.done
    if (typeof body?.text === 'string' && body.text.trim()) {
      data.text = body.text.trim()
    }
    if (
      typeof body?.priority === 'string' &&
      PRIORITIES.includes(body.priority)
    ) {
      data.priority = body.priority
    }

    if (Object.keys(data).length === 0) {
      return NextResponse.json(
        { error: 'Nothing to update' },
        { status: 400 }
      )
    }

    const task = await db.task.update({ where: { id }, data })
    return NextResponse.json(task)
  } catch (error) {
    console.error('PATCH /api/tasks/[id] failed:', error)
    return NextResponse.json(
      { error: 'Failed to update task' },
      { status: 500 }
    )
  }
}

export async function DELETE(
  _request: NextRequest,
  { params }: RouteContext
) {
  try {
    const { id } = await params
    await db.task.delete({ where: { id } })
    return NextResponse.json({ ok: true })
  } catch (error) {
    console.error('DELETE /api/tasks/[id] failed:', error)
    return NextResponse.json(
      { error: 'Failed to delete task' },
      { status: 500 }
    )
  }
}
