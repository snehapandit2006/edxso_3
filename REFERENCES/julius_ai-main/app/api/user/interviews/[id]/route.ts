import { NextResponse } from 'next/server';
import dbConnect from 'lib/utils/mongoConnection';
import InterviewSession from 'lib/models/InterviewSession';
import Message from 'lib/models/Message';
import Report from 'lib/models/Report';

export async function GET(req: Request, { params }: { params: { id: string } }) {
  try {
    const id = params.id;
    if (!id) return NextResponse.json({ error: 'id required' }, { status: 400 });

    await dbConnect();

    const session = (await InterviewSession.findById(id).lean()) as any;
    if (!session) return NextResponse.json({ error: 'Session not found' }, { status: 404 });

    const messages = await Message.find({ sessionId: session.sessionId }).sort({ timestamp: 1 }).lean();
    const report = await Report.findOne({ sessionId: session._id }).lean();

    return NextResponse.json({ ok: true, session, messages, report });
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : String(err);
    console.error('GET /api/user/interviews/[id] error', message);
    return NextResponse.json({ error: message }, { status: 500 });
  }
}
