import { useState, useRef, useCallback } from 'react';
import { useAuthStore } from '@/store/authStore';
import { useUserStore } from '@/store/userStore';
import { extractApiError } from '@/api/client';
import toast from 'react-hot-toast';
import clsx from 'clsx';

const MAX_FILE_SIZE_MB = 5;
const MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024;

export function ResumeUpload() {
  const { user } = useAuthStore();
  const { resumeUrl, uploadResume, isLoading } = useUserStore();
  const [isDragging, setIsDragging] = useState(false);
  const [localFile, setLocalFile] = useState<File | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const handleFile = useCallback(
    async (file: File) => {
      if (file.type !== 'application/pdf') {
        toast.error('Only PDF files are accepted');
        return;
      }
      if (file.size > MAX_FILE_SIZE_BYTES) {
        toast.error(`File must be under ${MAX_FILE_SIZE_MB}MB`);
        return;
      }
      if (!user) return;
      setLocalFile(file);
      try {
        await uploadResume(user.id, file);
        toast.success('Resume uploaded successfully');
      } catch (err) {
        toast.error(extractApiError(err));
        setLocalFile(null);
      }
    },
    [user, uploadResume]
  );

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) handleFile(file);
  };

  const onInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleFile(file);
  };

  return (
    <div className="max-w-md space-y-4">
      {/* Current resume */}
      {resumeUrl && (
        <div className="flex items-center gap-3 rounded-lg border border-green-200 bg-green-50 p-3">
          <svg className="h-5 w-5 text-green-600 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
          <div className="min-w-0 flex-1">
            <p className="text-sm font-medium text-green-800">Resume uploaded</p>
            <a
              href={resumeUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="truncate text-xs text-green-600 hover:underline"
            >
              View current resume
            </a>
          </div>
        </div>
      )}

      {/* Drop zone */}
      <div
        onDragEnter={() => setIsDragging(true)}
        onDragLeave={() => setIsDragging(false)}
        onDragOver={(e) => e.preventDefault()}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
        className={clsx(
          'flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 transition-colors',
          isDragging
            ? 'border-indigo-400 bg-indigo-50'
            : 'border-gray-300 bg-gray-50 hover:border-gray-400 hover:bg-gray-100'
        )}
      >
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf"
          className="hidden"
          onChange={onInputChange}
        />
        {isLoading ? (
          <div className="flex flex-col items-center gap-2">
            <svg className="h-8 w-8 animate-spin text-indigo-600" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
            </svg>
            <p className="text-sm text-indigo-600">Uploading {localFile?.name}...</p>
          </div>
        ) : (
          <>
            <svg className="mb-3 h-10 w-10 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
                d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12" />
            </svg>
            <p className="text-sm font-medium text-gray-700">
              {isDragging ? 'Drop your PDF here' : 'Drag & drop your resume PDF'}
            </p>
            <p className="mt-1 text-xs text-gray-500">or click to browse · Max {MAX_FILE_SIZE_MB}MB</p>
          </>
        )}
      </div>
    </div>
  );
}
