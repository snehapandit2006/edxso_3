import mongoose, { Document, Schema } from 'mongoose';

export interface IResume extends Document {
  filename: string;
  originalName: string;
  path: string;
  size: number;
  mimeType: string;
  sessionId?: mongoose.Types.ObjectId;
  extractedText?: string;
  createdAt: Date;
  updatedAt: Date;
}

const ResumeSchema: Schema = new Schema({
  filename: {
    type: String,
    required: true,
  },
  originalName: {
    type: String,
    required: true,
  },
  path: {
    type: String,
    required: true,
  },
  size: {
    type: Number,
    required: true,
  },
  mimeType: {
    type: String,
    required: true,
  },
  sessionId: {
    type: Schema.Types.ObjectId,
    ref: 'InterviewSession',
  },
  extractedText: {
    type: String,
  },
}, {
  timestamps: true,
});

// Force re-register to pick up schema changes during hot reload
delete (mongoose.models as any).Resume;
export default mongoose.model<IResume>('Resume', ResumeSchema);