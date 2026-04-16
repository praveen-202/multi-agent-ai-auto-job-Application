import { useState } from 'react';
import { Modal } from '@/components/Common/Modal';
import type { Application } from '@/types/application';

interface ManualFormModalProps {
  application: Application | null;
  onClose: () => void;
  onSubmit: (appId: string, answers: Array<{ question: string; answer: string }>) => Promise<void>;
}

export function ManualFormModal({ application, onClose, onSubmit }: ManualFormModalProps) {
  const questions = application?.pending_questions ?? [];
  const [answers, setAnswers] = useState<Record<string, string>>(() =>
    Object.fromEntries(questions.map((q) => [q.question, q.answer || '']))
  );
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (!application) return null;

  const handleSubmit = async () => {
    const filled = questions.map((q) => ({
      question: q.question,
      answer: answers[q.question] ?? '',
    }));

    const unanswered = filled.filter((f) => !f.answer.trim());
    if (unanswered.length > 0) {
      setError(`Please answer all questions (${unanswered.length} remaining).`);
      return;
    }

    setLoading(true);
    setError(null);
    try {
      await onSubmit(application.id, filled);
      onClose();
    } catch {
      setError('Failed to submit answers. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <Modal
      isOpen={true}
      onClose={onClose}
      title="Answer Required Questions"
      size="lg"
    >
      <div className="space-y-4">
        <p className="text-sm text-gray-500">
          The agent couldn't answer the following questions automatically.
          Your answers will be saved and used to auto-fill similar questions next time.
        </p>

        <div className="rounded-lg border border-blue-100 bg-blue-50 px-4 py-3 text-sm text-blue-700">
          <span className="font-medium">Job:</span> {application.job_title} at {application.company}
        </div>

        <div className="max-h-80 space-y-4 overflow-y-auto pr-1">
          {questions.map((q) => (
            <div key={q.question}>
              <label className="mb-1 block text-sm font-medium text-gray-700">
                {q.question}
              </label>
              <input
                type="text"
                className="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm
                           focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500"
                placeholder="Your answer..."
                value={answers[q.question] ?? ''}
                onChange={(e) =>
                  setAnswers((prev) => ({ ...prev, [q.question]: e.target.value }))
                }
              />
            </div>
          ))}
        </div>

        {error && (
          <p className="text-sm text-red-600">{error}</p>
        )}

        <div className="flex justify-end gap-3 pt-2">
          <button
            onClick={onClose}
            className="rounded-lg border border-gray-300 px-4 py-2 text-sm text-gray-700
                       hover:bg-gray-50 disabled:opacity-50"
            disabled={loading}
          >
            Cancel
          </button>
          <button
            onClick={handleSubmit}
            disabled={loading}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white
                       hover:bg-indigo-700 disabled:opacity-50"
          >
            {loading ? 'Submitting...' : 'Submit & Re-apply'}
          </button>
        </div>
      </div>
    </Modal>
  );
}
