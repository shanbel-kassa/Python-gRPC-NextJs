'use client';
import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { DepartmentalSalesService } from '../API/departmentalSalesAPIService';

interface JobStatus {
  status: 'queued' | 'running' | 'finished' | 'failed';
  processing_time?: number;
  departments?: number;
  rows_processed?: number;
  peak_memory_bytes?: number;
  download_url?: string;
  error?: string;
}

export default function DepartmentalSalesUploadForm() {
  const [jobId, setJobId] = useState<string | null>(null);
  const [jobData, setJobData] = useState<JobStatus | null>(null);
  const [isLoading, setLoading] = useState(false);
  const [progressText, setProgressText] = useState<string>('Waiting for upload...');

  const handleFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setLoading(true);
    setProgressText('Uploading file...');
    setJobData(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await DepartmentalSalesService.uploadDepartmentalSales(formData);

      const { job_id } = res;
      setJobId(job_id);
      setProgressText('File uploaded. Processing started...');
    } catch (err) {
      alert('Upload failed: ' + String(err));
      setLoading(false);
    }
  };

  // Poll the backend every 2s for job status
  useEffect(() => {
    if (!jobId) return;

    const interval = setInterval(async () => {
      try {
        const res = await DepartmentalSalesService.getDepartmentalSalesJobs(jobId);
        const data: JobStatus = res;
        setJobData(data);

        if (data.status === 'finished') {
          setProgressText('Processing complete!');
          clearInterval(interval);
          setLoading(false);
        } else if (data.status === 'running') {
          setProgressText('Processing in progress...');
        } else if (data.status === 'failed') {
          setProgressText('Processing failed: ' + (data.error || 'Unknown error'));
          clearInterval(interval);
          setLoading(false);
        }
      } catch (err) {
        console.error('Polling error:', err);
      }
    }, 2000);

    return () => clearInterval(interval);
  }, [jobId]);

  return (
    <div style={{ padding: 24, maxWidth: 600, margin: '0 auto', fontFamily: 'Arial' }}>
      <h1>Upload Departmental Sales CSV</h1>

      <input
        type='file'
        accept='.csv'
        onChange={handleFile}
        disabled={isLoading}
        style={{ marginBottom: 16 }}
      />

      <div style={{ marginTop: 16, fontSize: 16 }}>
        <strong>Status:</strong> {progressText}
      </div>

      {jobData && jobData.status === 'finished' && (
        <div style={{ marginTop: 24, borderTop: '1px solid #ddd', paddingTop: 16 }}>
          <h3>Processing Summary</h3>
          <ul style={{ lineHeight: 1.8 }}>
            <li><strong>Processing Time:</strong> {jobData.processing_time?.toFixed(2)} s</li>
            <li><strong>Departments:</strong> {jobData.departments ?? '—'}</li>
            <li><strong>Rows Processed:</strong> {jobData.rows_processed ?? '—'}</li>
            <li><strong>Peak Memory Usage:</strong> {jobData.peak_memory_bytes
              ? (jobData.peak_memory_bytes / 1024 / 1024).toFixed(2) + ' MB'
              : '—'}
            </li>
          </ul>


          {jobData.download_url && (
            <a
              href={jobData.download_url}
              target='_blank'
              rel='noreferrer'
              style={{
                display: 'inline-block',
                background: '#007bff',
                color: 'white',
                padding: '8px 16px',
                borderRadius: 6,
                textDecoration: 'none',
                marginTop: 8,
              }}
            >
              Download Processed File
            </a>
          )}
        </div>
      )}
    </div>
  );
}
