from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_mail import Mail, Message
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
import os
import re
from datetime import datetime
import logging
from email_validator import validate_email, EmailNotValidError

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend communication

# Configuration
app.config['SECRET_KEY'] = 'cupid2063'
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False
app.config['MAIL_USERNAME'] = 'cupid2063@gmail.com'
app.config['MAIL_PASSWORD'] = 'wuyq xjcp eoor ghmu'
app.config['MAIL_DEFAULT_SENDER'] = 'cupid2063@gmail.com'

# Initialize extensions
mail = Mail(app)

# Initialize Limiter
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"]
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Validation functions
def validate_name(name):
    """Validate name field"""
    if not name or len(name.strip()) < 2:
        return False, "Name must be at least 2 characters long"
    if len(name.strip()) > 50:
        return False, "Name must be less than 50 characters"
    if not re.match(r'^[a-zA-Z\s\-\'\.]+$', name.strip()):
        return False, "Name contains invalid characters"
    return True, ""

def validate_phone(phone):
    """Validate phone number (optional field)"""
    if not phone:
        return True, ""  # Phone is optional
    
    # Remove all non-digit characters for validation
    digits_only = re.sub(r'[^\d]', '', phone)
    if len(digits_only) < 10 or len(digits_only) > 15:
        return False, "Phone number must be between 10-15 digits"
    return True, ""

def validate_message_content(message):
    """Validate message content"""
    if not message or len(message.strip()) < 10:
        return False, "Message must be at least 10 characters long"
    if len(message.strip()) > 5000:
        return False, "Message must be less than 5000 characters"
    return True, ""

def sanitize_input(text):
    """Basic input sanitization"""
    if not text:
        return ""
    return text.strip()[:1000]  # Limit length and strip whitespace

@app.route('/api/contact', methods=['POST'])
@limiter.limit("5 per minute")  # Rate limiting
def submit_contact_form():
    try:
        # Get JSON data
        data = request.get_json()
        
        if not data:
            return jsonify({
                'success': False,
                'message': 'No data provided'
            }), 400

        # Extract and sanitize form fields
        first_name = sanitize_input(data.get('firstName', ''))
        last_name = sanitize_input(data.get('lastName', ''))
        email = sanitize_input(data.get('email', ''))
        phone = sanitize_input(data.get('phone', ''))
        company = sanitize_input(data.get('company', ''))
        service = sanitize_input(data.get('service', ''))
        message = sanitize_input(data.get('message', ''))

        # Validation
        errors = []

        # Validate required fields
        is_valid, error_msg = validate_name(first_name)
        if not is_valid:
            errors.append(f"First name: {error_msg}")

        is_valid, error_msg = validate_name(last_name)
        if not is_valid:
            errors.append(f"Last name: {error_msg}")

        # Validate email
        try:
            valid = validate_email(email)
            email = valid.email
        except EmailNotValidError as e:
            errors.append(f"Email: {str(e)}")

        # Validate optional phone
        is_valid, error_msg = validate_phone(phone)
        if not is_valid:
            errors.append(f"Phone: {error_msg}")

        # Validate message
        is_valid, error_msg = validate_message_content(message)
        if not is_valid:
            errors.append(f"Message: {error_msg}")

        if errors:
            return jsonify({
                'success': False,
                'message': 'Validation failed',
                'errors': errors
            }), 400

        # Send email notification to your email
        try:
            # Email to you (cupid2063@gmail.com)
            admin_subject = f"🚨 New Contact Form Submission from {first_name} {last_name}"
            admin_body = f"""
NEW CONTACT FORM SUBMISSION RECEIVED!

==== CONTACT DETAILS ====
Name: {first_name} {last_name}
Email: {email}
Phone: {phone or 'Not provided'}
Company: {company or 'Not provided'}
Service Interest: {service or 'Not specified'}
Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

==== MESSAGE ====
{message}

==== NEXT STEPS ====
- Reply to: {email}
- Follow up within 24 hours
- Log this inquiry in your CRM

---
This email was automatically sent from the Nexus Consulting contact form.
            """.strip()

            admin_msg = Message(
                subject=admin_subject,
                recipients=['cupid2063@gmail.com'],  # Your email
                body=admin_body,
                sender=app.config['MAIL_DEFAULT_SENDER']
            )
            
            # Send the email
            mail.send(admin_msg)
            logger.info(f"Email sent successfully to cupid2063@gmail.com for submission from {email}")

            # Optional: Send confirmation email to the user
            try:
                user_subject = "Thank you for contacting Nexus Consulting! ✅"
                user_body = f"""
Dear {first_name},

Thank you for reaching out to Nexus Consulting! 

We have successfully received your message and will get back to you within 24 hours.

Here's a summary of your submission:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Name: {first_name} {last_name}
• Email: {email}
• Service Interest: {service or 'General inquiry'}
• Submitted: {datetime.now().strftime('%Y-%m-%d at %H:%M:%S')}
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Your inquiry is important to us, and one of our consultants will review your message and respond promptly.

If you have any urgent questions, please don't hesitate to call us at +1 (555) 123-4567.

Best regards,
The Nexus Consulting Team

---
This is an automated confirmation email. Please do not reply to this email.
For urgent matters, contact us directly at cupid2063@gmail.com
                """.strip()

                user_msg = Message(
                    subject=user_subject,
                    recipients=[email],
                    body=user_body,
                    sender=app.config['MAIL_DEFAULT_SENDER']
                )
                mail.send(user_msg)
                logger.info(f"Confirmation email sent to {email}")
                
            except Exception as user_email_error:
                logger.warning(f"Failed to send confirmation email to user: {str(user_email_error)}")
                # Don't fail the whole request if user confirmation fails

            # Log successful submission
            logger.info(f"Contact form submitted successfully by {email} - Admin notified")

            return jsonify({
                'success': True,
                'message': 'Thank you for your message! We\'ll get back to you within 24 hours.'
            }), 200

        except Exception as email_error:
            logger.error(f"Email sending failed: {str(email_error)}")
            return jsonify({
                'success': False,
                'message': 'There was an error sending your message. Please try again later or contact us directly at cupid2063@gmail.com.'
            }), 500

    except Exception as e:
        logger.error(f"Contact form error: {str(e)}")
        return jsonify({
            'success': False,
            'message': 'An unexpected error occurred. Please try again later.'
        }), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'mail_configured': bool(app.config.get('MAIL_USERNAME'))
    }), 200

@app.route('/api/test-email', methods=['GET'])
def test_email():
    """Test email configuration"""
    try:
        test_msg = Message(
            subject="Test Email - Nexus Consulting Backend",
            recipients=['cupid2063@gmail.com'],
            body="This is a test email to verify the email configuration is working correctly.",
            sender=app.config['MAIL_DEFAULT_SENDER']
        )
        mail.send(test_msg)
        logger.info("Test email sent successfully")
        return jsonify({
            'success': True,
            'message': 'Test email sent successfully to cupid2063@gmail.com'
        }), 200
    except Exception as e:
        logger.error(f"Test email failed: {str(e)}")
        return jsonify({
            'success': False,
            'message': f'Test email failed: {str(e)}'
        }), 500

@app.errorhandler(429)
def ratelimit_handler(e):
    return jsonify({
        'success': False,
        'message': 'Too many requests. Please try again later.'
    }), 429

@app.errorhandler(404)
def not_found(e):
    return jsonify({
        'success': False,
        'message': 'Endpoint not found'
    }), 404

if __name__ == '__main__':
    # Startup checks
    logger.info("Starting Nexus Consulting Contact Form Backend...")
    logger.info(f"Mail server: {app.config['MAIL_SERVER']}")
    logger.info(f"Mail username: {app.config['MAIL_USERNAME']}")
    logger.info("Email notifications will be sent to: cupid2063@gmail.com")
    
    # Run the app
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    
    print("=" * 60)
    print("🚀 NEXUS CONSULTING BACKEND STARTED")
    print(f"📧 Email notifications: cupid2063@gmail.com")
    print(f"🌐 Server running on: http://localhost:{port}")
    print(f"🔍 Health check: http://localhost:{port}/api/health")
    print(f"✅ Test email: http://localhost:{port}/api/test-email")
    print("=" * 60)
    
    app.run(host='0.0.0.0', port=port, debug=debug)