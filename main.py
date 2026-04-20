import os
from sources.config import LOG_LEVEL, GPCR_IDS_FILE, JSON_DATABASE_FILE, VISUALIZATION_OUTPUT
from utils import get_logger, setup_logging

# Initialize logging system
logger = setup_logging("biomed", LOG_LEVEL)


def main():
    print("=== GPCR pipeline starting ===")
    logger.info("Starting GPCR pipeline")
    
    try:
        print("Fetching UniProt IDs")
        logger.info("Step 1: Fetching UniProt IDs")
        if not GPCR_IDS_FILE.exists():
            try:
                print("no cached ID file, downloading...")
                from sources.apis.fetch_uniprot_id import fetch_all_gpcr_ids
                fetch_all_gpcr_ids()
                logger.info("UniProt IDs downloaded")
                print("IDs downloaded")
            except Exception as e:
                logger.error(f"Failed to fetch IDs: {e}")
                print("failed to fetch IDs, exiting")
                return False
        else:
            logger.info("Using cached UniProt ID list")
            print("using cached UniProt ID file")
        
        print("Building database")
        logger.info("Step 2: Building database")
        try:
            from sources.database_builder import build_database
            success = build_database()
            if not success:
                logger.error("Database build failed")
                print("database build failed")
                return False
            logger.info("Database built successfully")
            print("database built")
        except Exception as e:
            logger.error(f"Database build error: {e}")
            print("database build error, exiting")
            return False
        
        print("Generating visualization")
        logger.info("Step 3: Generating visualization (dynamic)")
        try:
            from sources.dynamic_vis import build_html
            html = build_html()
            with open(VISUALIZATION_OUTPUT, "w", encoding="utf-8") as f:
                f.write(html)
            logger.info(f"Visualization generated: {VISUALIZATION_OUTPUT}")
            print(f"visualization created: {VISUALIZATION_OUTPUT}")
        except Exception as e:
            logger.error(f"Visualization error: {e}")
            print("visualization error")
            return False
        
        logger.info(f"Pipeline complete. Open {VISUALIZATION_OUTPUT} to view results")
        print("Pipeline complete")
        print(f"Open {VISUALIZATION_OUTPUT} to view results")
        return True
        
    except Exception as e:
        logger.error(f"Pipeline failed: {e}", exc_info=True)
        return False


def start_server():
    """Start Flask visualization server."""
    try:
        logger.info("Starting Flask server for visualization")
        print("\n=== Starting GPCR Network Visualization Server ===")
        
        from sources.dynamic_vis import app
        
        print("Server starting on http://localhost:5000")
        print("Press Ctrl+C to stop")
        logger.info("Flask server started on http://localhost:5000")
        
        app.run(debug=False, host='0.0.0.0', port=5000)
        
    except Exception as e:
        logger.error(f"Server failed to start: {e}", exc_info=True)
        print(f"Server error: {e}")
        return False


if __name__ == "__main__":
    import sys
    
    # Run the pipeline
    pipeline_success = main()
    
    if pipeline_success:
        # If pipeline succeeds, start the server
        print("\n" + "="*50)
        print("Pipeline successful. Launching server...")
        print("="*50)
        
        try:
            start_server()
        except KeyboardInterrupt:
            print("\nServer stopped by user")
            logger.info("Server stopped by user")
            sys.exit(0)
    else:
        # If pipeline fails, exit without starting server
        print("\nPipeline failed. Not starting server.")
        logger.error("Pipeline failed, server not started")
        sys.exit(1)