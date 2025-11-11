"""
Tools for the workflow agents.
"""

from datetime import datetime
from typing import Literal
from pydantic import BaseModel, Field


class BookAppointmentInput(BaseModel):
    """Schema for booking an appointment."""
    
    name: str = Field(description="Full name of the patient")
    age: int = Field(description="Age of the patient", ge=0, le=150)
    appointment_type: Literal["children's", "adult's"] = Field(
        description="Type of appointment - either 'children's' or 'adult's'"
    )
    datetime: str = Field(
        description="Desired appointment date and time in YYYY-MM-DD HH:MM format"
    )


def book_appointment(name: str, age: int, appointment_type: str, datetime_str: str) -> str:
    """Book an appointment for a patient."""
    try:
        appointment = BookAppointmentInput(name=name, age=age, appointment_type=appointment_type, datetime=datetime_str)
        parsed_dt = datetime.strptime(appointment.datetime, "%Y-%m-%d %H:%M")
        
        return f"""✅ Appointment Booked Successfully!

Patient Name: {appointment.name}
Age: {appointment.age}
Appointment Type: {appointment.appointment_type}
Date & Time: {parsed_dt.strftime("%B %d, %Y at %I:%M %p")}

Please arrive 10 minutes early. See you soon!"""
    except ValueError:
        return "Error: Invalid datetime format. Please use YYYY-MM-DD HH:MM format."
    except Exception as e:
        return f"Error booking appointment: {str(e)}"


class PlaceOrderInput(BaseModel):
    """Schema for placing an order."""
    
    customer_name: str = Field(description="Customer's full name")
    email: str = Field(description="Customer's email address")
    product: Literal["laptop", "phone", "tablet", "headphones"] = Field(
        description="Product to order"
    )
    quantity: int = Field(description="Number of items to order", ge=1, le=10)
    shipping_address: str = Field(description="Shipping address")


def place_order(customer_name: str, email: str, product: str, quantity: int, shipping_address: str) -> str:
    """Place an order for a product."""
    try:
        order = PlaceOrderInput(
            customer_name=customer_name,
            email=email,
            product=product,
            quantity=quantity,
            shipping_address=shipping_address
        )
        
        # Calculate mock pricing
        prices = {"laptop": 999, "phone": 699, "tablet": 499, "headphones": 199}
        total = prices.get(order.product, 0) * order.quantity
        
        return f"""✅ Order Placed Successfully!

Order #: ORD-{datetime.now().strftime("%Y%m%d-%H%M%S")}
Customer: {order.customer_name}
Email: {order.email}

Product: {order.product.title()}
Quantity: {order.quantity}
Total: ${total:,}

Shipping To:
{order.shipping_address}

You will receive a confirmation email at {order.email} shortly.
Estimated delivery: 3-5 business days."""
    except Exception as e:
        return f"Error placing order: {str(e)}"


class CreateSupportTicketInput(BaseModel):
    """Schema for creating a support ticket."""
    
    customer_name: str = Field(description="Customer's full name")
    email: str = Field(description="Customer's email address")
    device_type: Literal["laptop", "desktop", "mobile", "tablet"] = Field(
        description="Type of device having issues"
    )
    issue_description: str = Field(description="Detailed description of the issue")
    urgency_level: Literal["low", "medium", "high"] = Field(
        description="Priority level of the ticket"
    )
    has_premium: str = Field(description="Whether customer has premium support", default="no")


def create_support_ticket(customer_name: str, email: str, device_type: str, 
                         issue_description: str, urgency_level: str, has_premium: str = "no") -> str:
    """Create a technical support ticket."""
    try:
        ticket = CreateSupportTicketInput(
            customer_name=customer_name,
            email=email,
            device_type=device_type,
            issue_description=issue_description,
            urgency_level=urgency_level,
            has_premium=has_premium
        )
        
        # Generate ticket number
        ticket_num = f"TKT-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        
        # Calculate response time based on priority
        response_times = {
            "low": "3-5 business days",
            "medium": "24 hours",
            "high": "2 hours" if has_premium == "yes" else "24 hours"
        }
        response_time = response_times.get(ticket.urgency_level, "24 hours")
        
        # Determine support tier
        support_tier = "Premium Support" if has_premium == "yes" and urgency_level == "high" else "Standard Support"
        
        return f"""✅ Support Ticket Created Successfully!

Ticket #: {ticket_num}
Customer: {ticket.customer_name}
Email: {ticket.email}

Device: {ticket.device_type.title()}
Priority: {ticket.urgency_level.upper()}
Support Tier: {support_tier}

Issue Description:
{ticket.issue_description}

Expected Response Time: {response_time}

You will receive email updates at {ticket.email}.
Thank you for contacting technical support!"""
    except Exception as e:
        return f"Error creating support ticket: {str(e)}"


# Map tool names to functions
TOOL_MAP = {
    "book_appointment": book_appointment,
    "place_order": place_order,
    "create_support_ticket": create_support_ticket
}

