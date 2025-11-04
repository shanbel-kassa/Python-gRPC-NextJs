import unittest
from typing import Dict
from grpc_service.aggregator import StreamingCSVAggregator 

class TestStreamingCSVAggregator(unittest.TestCase):

    def setUp(self):
        # Sample data that mimics a CSV file content
        self.header = "Department Name,Product,Number of Sales\n"
        self.data_chunk1 = "Electronics,Laptop,50\n"
        self.data_chunk2 = "Groceries,Milk,100\nClothing,Shirt,20\n"
        self.data_chunk3 = "Electronics,Phone,150" # No final newline
        self.data_chunk4 = "\n" # A final newline to flush the last line

    def test_full_stream_aggregation(self):
        """Test aggregation across multiple chunks including header skip and finalization."""
        aggregator = StreamingCSVAggregator()
        
        # 1. Feed Header (should be skipped)
        aggregator.feed_bytes(self.header.encode('utf-8'))
        
        # 2. Feed Chunk 1
        aggregator.feed_bytes(self.data_chunk1.encode('utf-8'))
        
        # 3. Feed Chunk 2 (contains two complete lines)
        aggregator.feed_bytes(self.data_chunk2.encode('utf-8'))
        
        # 4. Feed Chunk 3 (leaves a partial line in the buffer)
        aggregator.feed_bytes(self.data_chunk3.encode('utf-8'))
        
        # 5. Finalize the stream
        aggregator.finalize()
        
        expected_totals = {
            "Electronics": 50 + 150,
            "Groceries": 100,
            "Clothing": 20
        }
        self.assertEqual(aggregator.get_totals(), expected_totals)

    def test_chunk_splitting(self):
        """Test handling of a line split across two chunks."""
        aggregator = StreamingCSVAggregator()
        aggregator.feed_bytes(self.header.encode('utf-8'))

        # Split the line "Electronics,Laptop,50\n" across two feeds
        split_line = "Electr"
        split_end = "onics,Laptop,50\n"
        
        aggregator.feed_bytes(split_line.encode('utf-8'))
        self.assertEqual(aggregator.get_totals(), {}) # Nothing processed yet

        aggregator.feed_bytes(split_end.encode('utf-8'))
        aggregator.finalize()
        
        expected_totals = {"Electronics": 50}
        self.assertEqual(aggregator.get_totals(), expected_totals)

    def test_bad_data_handling(self):
        """Test lines that are malformed (IndexError or ValueError) are skipped."""
        aggregator = StreamingCSVAggregator()
        aggregator.feed_bytes(self.header.encode('utf-8'))
        
        # Good line
        aggregator.feed_bytes("Adept,Product,10\n".encode('utf-8'))
        
        # Bad line 1 (missing sales column - IndexError)
        aggregator.feed_bytes("BadDept,Product\n".encode('utf-8'))
        
        # Bad line 2 (non-numeric sales - ValueError)
        aggregator.feed_bytes("OtherDept,Product,X\n".encode('utf-8'))
        
        # Good line
        aggregator.feed_bytes("Adept,Product,5\n".encode('utf-8'))
        
        aggregator.finalize()
        
        expected_totals = {"Adept": 15}
        self.assertEqual(aggregator.get_totals(), expected_totals)

    def test_empty_input(self):
        """Test that an empty stream results in empty totals."""
        aggregator = StreamingCSVAggregator()
        aggregator.finalize()
        self.assertEqual(aggregator.get_totals(), {})

# if __name__ == '__main__':
#     unittest.main()