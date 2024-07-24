# Odoo Location Module

A comprehensive Odoo module for vehicle rental management system.

## Overview

This module provides a complete solution for managing vehicle rentals, from client management to contract handling, maintenance tracking, and payment processing.

## Features

### Client Management
- Client profile with personal information (name, ID number, passport)
- Driver's license information with type and expiration date
- Contact details and additional notes
- Age calculation based on date of birth
- Validation for phone numbers (8 digits) and ID numbers

### Vehicle Management
- Complete vehicle inventory system
- Vehicle details (brand, model, chassis number)
- Vehicle status tracking (Available, Reserved, In Maintenance, etc.)
- Insurance and technical inspection date management
- Kilometre tracking and pricing per day
- Vehicle image storage
- Daily rental rate management

### Rental Contracts
- Create and manage rental contracts between clients and vehicles
- Automatic calculation of rental duration and total cost
- Support for second driver registration
- Deposit management with partial/full return tracking
- Contract status and history tracking

### Additional Features
- **Checklists**: Pre-rental and post-rental vehicle inspection checklists
- **Encaissement (Payments)**: Payment tracking and management
- **Maintenance**: Vehicle maintenance scheduling and tracking
- **Suppliers**: Supplier management for spare parts and services
- **Services**: Service records and billing
- **WhatsApp Integration**: Automated WhatsApp messaging wizard for client communication

## Technical Stack

- **Framework**: Odoo (depends on base, portal, utm, mail, l10n_co, board modules)
- **Author**: Chadi Kammoun & Salim Boussaid
- **Company**: IA4MED
- **License**: LGPL-3
- **Version**: 1.0

## Installation

1. Clone this repository into your Odoo addons directory
2. Restart the Odoo service
3. Go to Apps menu and search for "Location test"
4. Click Install

## Module Structure

```
location_test/
├── models/              # Database models and business logic
├── views/               # UI definitions (XML)
├── data/                # Default data and records
├── security/            # Security rules and access controls
├── wizard/              # Wizard interfaces (e.g., WhatsApp messaging)
├── static/              # CSS and other static assets
└── __manifest__.py      # Module manifest and configuration
```

## Database Models

- **location.client**: Client/customer information
- **location.vehicle**: Vehicle inventory
- **location.contrat**: Rental contracts
- **location.checklist**: Vehicle inspection checklists
- **location.encaissement**: Payment records
- **location.maintenance**: Maintenance records
- **location.fournisseur**: Supplier information
- **location.service**: Service records
- **constructeur**: Vehicle manufacturer information

## Configuration

Security rules and access controls are defined in `security/` directory:
- `security.xml`: Role-based access controls
- `ir.model.access.csv`: Model-level permissions

## License

This module is licensed under LGPL-3. See LICENSE file for details.

## Support

For issues, questions, or contributions, please contact:
- **Chadi Kammoun**
- **Salim Boussaid**
