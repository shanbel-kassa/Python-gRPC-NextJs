import os
import sys
import asyncio
import grpc
from . import csv_upload_pb2 as pb2
from . import csv_upload_pb2_grpc as pb2_grpc
from .aggregator import StreamingCSVAggregator
from .storage import write_totals_csv

from dotenv import load_dotenv


load_dotenv() 

class CsvService(pb2_grpc.CsvServiceServicer):
    async def Upload(self, request_iterator, context):
        aggregator = StreamingCSVAggregator()
        url = os.environ.get("BASE_URL")
        filename = None
        async for req in request_iterator:
            if req.HasField("meta"):
                filename = req.meta.filename
                continue
            if req.chunk:
                aggregator.feed_bytes(req.chunk)
        aggregator.finalize()
        totals = aggregator.get_totals()
        file_id = write_totals_csv(totals)
        download_url = f"{url}/files/{file_id}/get_file"
        return pb2.UploadResponse(file_id=file_id, download_url=download_url, departments=len(totals), rows_processed=aggregator.rows_processed)

async def serve() -> None:
    listen_addr = os.environ.get("GRPC_SERVER_ADDR", "localhost:50051")
    server = grpc.aio.server()
    pb2_grpc.add_CsvServiceServicer_to_server(CsvService(), server)
    server.add_insecure_port(listen_addr)
    print(f"gRPC server listening on {listen_addr}")
    await server.start()
    await server.wait_for_termination()

if __name__ == "__main__":
    asyncio.run(serve())
