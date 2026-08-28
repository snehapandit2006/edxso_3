import { NextResponse } from 'next/server';
import dbConnect from '../../../../lib/utils/mongoConnection';
import InterviewSession from '../../../../lib/models/InterviewSession';
import Interview from '../../../../lib/models/Interview';

export async function GET(req: Request) {
  try {
    const url = new URL(req.url);
    const recruiterIdParam = url.searchParams.get('recruiterId');

    await dbConnect();

    if (recruiterIdParam) {
      const interviews = await Interview.find({ userId: recruiterIdParam }).sort({ createdAt: -1 }).limit(100).lean();
      return NextResponse.json({ ok: true, interviews });
    }

    const sessions = await InterviewSession.find({}).sort({ createdAt: -1 }).limit(100).lean();
    return NextResponse.json({ ok: true, sessions });
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : String(err);
    console.error('GET /api/user/interviews error', message);
    return NextResponse.json({ error: message }, { status: 500 });
  }
}
