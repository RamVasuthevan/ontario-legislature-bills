import argparse
import logging
import time
from collections import defaultdict

from src import bills, log_config, parliaments, statuses

log_config.configure_logging()

WAIT_SECONDS = 1


def session_key(url: str) -> str:
    return url.rstrip("/")


def sessions_to_scrape(new_parliaments, old_parliaments, full: bool) -> set:
    if full:
        return {session_key(p.url) for p in new_parliaments}
    old_end_dates = {session_key(p.url): p.end_date for p in old_parliaments}
    return {
        session_key(p.url)
        for p in new_parliaments
        if p.end_date.lower() == "present"
        or old_end_dates.get(session_key(p.url)) != p.end_date
    }


def scrape_session(parliament):
    logging.info(f"Extracting bill data for {parliament.url} from {parliament.url}")
    bill_html_content = bills.extract(parliament.url)
    time.sleep(WAIT_SECONDS)
    bill_data = bills.transform(parliament.url, bill_html_content)

    status_data = []
    for bill in bill_data:
        logging.info(
            f"Extracting status data for Bill {bill.bill_number}, {bill.bill_title}, {bill.parliament} from {bill.url_title+statuses.STATUS_URL_SUFFIX}"
        )
        status_html_content = statuses.extract(bill.url_title)
        time.sleep(WAIT_SECONDS)
        status_data.extend(
            statuses.transform(
                bill.parliament, bill.bill_number, bill.bill_title, status_html_content
            )
        )
    return bill_data, status_data


def main(full: bool = False):
    logging.info(
        "Starting the extraction process for parliament data from the URL: "
        + parliaments.PARLIAMENTS_URL
    )
    parliament_html_content = parliaments.extract()
    time.sleep(WAIT_SECONDS)
    parliament_data = parliaments.transform(parliament_html_content)
    logging.info(
        f"Parliament data extraction and transformation completed. {len(parliament_data)} records extracted."
    )

    to_scrape = sessions_to_scrape(parliament_data, parliaments.read_csv(), full)

    parliaments.load(parliament_data)
    logging.info(
        f"Parliament data saved to '{parliaments.CSV_FILENAME}' successfully!"
    )

    old_bills = defaultdict(list)
    for bill in bills.read_csv():
        old_bills[session_key(bill.parliament)].append(bill)
    old_statuses = defaultdict(list)
    for status in statuses.read_csv():
        old_statuses[session_key(status.parliament)].append(status)

    all_bill_data = []
    all_status_data = []
    for parliament in parliament_data:
        key = session_key(parliament.url)
        if key in to_scrape or key not in old_bills:
            bill_data, status_data = scrape_session(parliament)
        else:
            logging.info(
                f"Keeping saved data for {parliament.parliament}: the session has ended and was already scraped."
            )
            bill_data, status_data = old_bills[key], old_statuses[key]
        all_bill_data.extend(bill_data)
        all_status_data.extend(status_data)

    logging.info(
        f"Bill data extraction and transformation completed. {len(all_bill_data)} records extracted."
    )
    bills.load(all_bill_data)
    logging.info(f"Detailed bill data saved to '{bills.CSV_FILENAME}' successfully!")

    logging.info(
        f"Status data extraction and transformation completed. {len(all_status_data)} records extracted."
    )
    statuses.load(all_status_data)
    logging.info(f"Status data saved to '{statuses.CSV_FILENAME}' successfully!")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--full",
        action="store_true",
        help="Scrape every session, not only those that are ongoing or changed since the last run.",
    )
    main(full=parser.parse_args().full)
