import { NextRequest, NextResponse } from 'next/server'
import { db } from '@/lib/db'

const PRIORITIES = ['low', 'medium', 'high']

export async function GET() {
  try {
    const tasks = await db.task.findMany({
      orderBy: { createdAt: 'desc' },
    })
    return NextResponse.json(tasks)
  } catch (error) {
    console.error('GET /api/tasks failed:', error)
    return NextResponse.json(
      { error: 'Failed to load tasks' },
      { status: 500 }
    )
  }
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json()
    const text = typeof body?.text === 'string' ? body.text.trim() : ''
    const priority =
      typeof body?.priority === 'string' && PRIORITIES.includes(body.priority)
        ? body.priority
        : 'medium'

    if (!text) {
      return NextResponse.json(
        { error: 'Task text is required' },
        { status: 400 }
      )
    }
    if (text.length > 200) {
      return NextResponse.json(
        { error: 'Task text is too long (max 200 characters)' },
        { status: 400 }
      )
    }

    const task = await db.task.create({
      data: { text, priority },
    })
    return NextResponse.json(task, { status: 201 })
  } catch (error) {
    console.error('POST /api/tasks failed:', error)
    return NextResponse.json(
      { error: 'Failed to create task' },
      { status: 500 }
    )
  }
}
