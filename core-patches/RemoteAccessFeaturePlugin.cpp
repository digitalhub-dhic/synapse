/*
 * RemoteAccessFeaturePlugin.cpp - implementation of RemoteAccessFeaturePlugin class
 *
 * Copyright (c) 2017-2026 Tobias Junghans <tobydox@veyon.io>
 *
 * This file is part of Veyon - https://veyon.io
 *
 * This program is free software; you can redistribute it and/or
 * modify it under the terms of the GNU General Public
 * License as published by the Free Software Foundation; either
 * version 2 of the License, or (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the GNU
 * General Public License for more details.
 *
 * You should have received a copy of the GNU General Public
 * License along with this program (see COPYING); if not, write to the
 * Free Software Foundation, Inc., 59 Temple Place - Suite 330,
 * Boston, MA 02111-1307, USA.
 *
 */

#include <QApplication>
#include <QBuffer>
#include <QClipboard>
#include <QFutureWatcher>
#include <QHostAddress>
#include <QInputDialog>
#include <QMessageBox>
#include <QNetworkInterface>
#include <QProgressDialog>
#include <QPushButton>
#include <QThread>
#include <QTcpSocket>
#include <QThreadPool>

#include <algorithm>

#include <QtConcurrent/QtConcurrentMap>

#include <QScreen>
#include "AuthenticationCredentials.h"
#include "FeatureWorkerManager.h"
#include "PlatformCoreFunctions.h"
#include "PlatformInputDeviceFunctions.h"
#include "RemoteAccessFeaturePlugin.h"
#include "RemoteAccessWidget.h"
#include "VeyonConfiguration.h"
#include "VeyonCore.h"
#include "VeyonMasterInterface.h"
#include "VeyonServerInterface.h"
#include "VncView.h"


namespace
{

QStringList discoverLocalDigiAgentComputers( QWidget* parent )
{
	QStringList addresses;
	constexpr qsizetype MaximumAddresses = 1024;
	constexpr quint32 MaximumHostsPerNetwork = 1022;

	for( const auto& networkInterface : QNetworkInterface::allInterfaces() )
	{
		if( networkInterface.flags().testFlag( QNetworkInterface::IsUp ) == false ||
			networkInterface.flags().testFlag( QNetworkInterface::IsLoopBack ) )
		{
			continue;
		}

		for( const auto& entry : networkInterface.addressEntries() )
		{
			if( entry.ip().protocol() != QAbstractSocket::IPv4Protocol )
			{
				continue;
			}

			bool addressValid = false;
			bool maskValid = false;
			const auto localAddress = entry.ip().toIPv4Address( &addressValid );
			const auto netmask = entry.netmask().toIPv4Address( &maskValid );
			if( addressValid == false || maskValid == false )
			{
				continue;
			}

			const auto hostMask = ~netmask;
			const auto hostCount = hostMask - 1;
			if( hostCount == 0 || hostCount > MaximumHostsPerNetwork )
			{
				continue;
			}

			const auto networkAddress = localAddress & netmask;
			const auto broadcastAddress = networkAddress | hostMask;
			for( auto candidate = networkAddress + 1; candidate < broadcastAddress; ++candidate )
			{
				if( candidate == localAddress )
				{
					continue;
				}

				const auto address = QHostAddress( candidate ).toString();
				if( addresses.contains( address ) == false )
				{
					addresses.append( address );
					if( addresses.size() >= MaximumAddresses )
					{
						break;
					}
				}
			}
			if( addresses.size() >= MaximumAddresses )
			{
				break;
			}
		}
		if( addresses.size() >= MaximumAddresses )
		{
			break;
		}
	}

	if( addresses.isEmpty() )
	{
		return {};
	}

	const auto port = static_cast<quint16>( VeyonCore::config().veyonServerPort() );
	QThreadPool threadPool;
	threadPool.setMaxThreadCount( qBound( 8, QThread::idealThreadCount() * 4, 32 ) );
	QFutureWatcher<QStringList> watcher;
	QProgressDialog progress( QObject::tr( "Searching the local network for DigiAgent computers..." ),
							  QString(), 0, addresses.size(), parent );
	progress.setWindowTitle( QObject::tr( "DigiAgent discovery" ) );
	progress.setWindowModality( Qt::WindowModal );
	progress.setMinimumDuration( 0 );
	progress.setCancelButton( nullptr );
	QObject::connect( &watcher, &QFutureWatcher<QStringList>::progressValueChanged,
					  &progress, &QProgressDialog::setValue );
	watcher.setFuture( QtConcurrent::mappedReduced<QStringList>(
								   &threadPool, addresses,
								   [port]( const QString& address )
	{
		QTcpSocket socket;
		socket.connectToHost( address, port );
		if( socket.waitForConnected( 250 ) == false )
		{
			return QString();
		}

		if( socket.waitForReadyRead( 250 ) == false )
		{
			return QString();
		}

		return socket.read( 12 ).startsWith( "RFB " ) ? address : QString();
	},
	[]( QStringList& found, const QString& address )
	{
		if( address.isEmpty() == false && found.contains( address ) == false )
		{
			found.append( address );
		}
	},
	QStringList{} ) );
	progress.exec();

	auto foundComputers = watcher.result();
	std::sort( foundComputers.begin(), foundComputers.end(), []( const QString& left, const QString& right )
	{
		return QHostAddress( left ).toIPv4Address() < QHostAddress( right ).toIPv4Address();
	} );
	return foundComputers;
}

}


RemoteAccessFeaturePlugin::RemoteAccessFeaturePlugin( QObject* parent ) :
	QObject( parent ),
	m_remoteAccessFeature( QStringLiteral( "RemoteAccess" ),
						   Feature::Flag::Session | Feature::Flag::Master,
						   Feature::Uid( "5b14a938-16e4-4fa0-8a6c-9419b489a201" ),
						   Feature::Uid(),
						   tr( "Remote" ), {},
						   tr( "Remote access a computer (control or view)." ),
						   QStringLiteral(":/remoteaccess/krdc.png") ),
	m_remoteControlFeature( QStringLiteral( "RemoteControl" ),
							Feature::Flag::Session | Feature::Flag::AllComponents,
							Feature::Uid( "ca00ad68-1709-4abe-85e2-48dff6ccf8a2" ),
							m_remoteAccessFeature.uid(),
							tr( "Remote control" ), {},
							tr( "Open a remote control window for a computer." ),
							QStringLiteral(":/remoteaccess/krdc.png") ),
	m_remoteViewFeature( QStringLiteral( "RemoteView" ),
						 Feature::Flag::Session | Feature::Flag::Master,
						 Feature::Uid( "a18e545b-1321-4d4e-ac34-adc421c6e9c8" ),
						 m_remoteAccessFeature.uid(),
						 tr( "Remote view" ), {},
						 tr( "Open a remote view for a computer without interaction." ),
						 QStringLiteral(":/remoteaccess/kmag.png") ),
	m_clipboardExchangeFeature(QStringLiteral("ClipboardExchange"),
								Feature::Flag::Meta,
								Feature::Uid("8fa73e19-3d66-4d59-9783-c2a1bb07e20e"),
								Feature::Uid(),
								tr("Exchange clipboard contents"), {}, {}),
	m_features({m_remoteAccessFeature, m_remoteControlFeature, m_remoteViewFeature, m_clipboardExchangeFeature}),
	m_commands( {
{ QStringLiteral("remote"), m_remoteAccessFeature.displayName() },
{ QStringLiteral("view"), m_remoteViewFeature.displayName() },
{ QStringLiteral("control"), m_remoteControlFeature.displayName() },
{ QStringLiteral("help"), tr( "Show help about command" ) },
				} ),
	m_clipboardSynchronizationDisabled(VeyonCore::config().clipboardSynchronizationDisabled())
{
	if (VeyonCore::component() == VeyonCore::Component::Server && m_clipboardSynchronizationDisabled == false)
	{
		connect (QGuiApplication::clipboard(), &QClipboard::dataChanged,
				 this, &RemoteAccessFeaturePlugin::updateClipboardData);
	}
}



RemoteAccessFeaturePlugin::~RemoteAccessFeaturePlugin()
{
	setPrivacyScreen( false );
}



const FeatureList &RemoteAccessFeaturePlugin::featureList() const
{
	return m_features;
}



bool RemoteAccessFeaturePlugin::controlFeature(Feature::Uid featureUid, Operation operation, const QVariantMap& arguments,
											   const ComputerControlInterfaceList& computerControlInterfaces)
{
	if (hasFeature(featureUid) &&
		operation == Operation::Start)
	{
		sendFeatureMessage(FeatureMessage{featureUid}
								.addArgument(Argument::HostName, arguments.value(argToString(Argument::HostName))),
							computerControlInterfaces);
		return true;
	}

	return false;
}



bool RemoteAccessFeaturePlugin::startFeature( VeyonMasterInterface& master, const Feature& feature,
											  const ComputerControlInterfaceList& computerControlInterfaces )
{
	Q_UNUSED(computerControlInterfaces)

	if( hasFeature( feature.uid() ) == false )
	{
		return false;
	}

	const auto viewOnly = feature.uid() == m_remoteViewFeature.uid() ||
						  remoteControlEnabled() == false;

	const auto selectedComputerControlInterfaces = master.selectedComputerControlInterfaces();

	if (selectedComputerControlInterfaces.count() > 0)
	{
		for (const auto& computerControlInterface : selectedComputerControlInterfaces)
		{
			createRemoteAccessWindow(computerControlInterface, viewOnly);
		}
	}
	else
	{
		if( initAuthentication() == false )
		{
			return false;
		}

		QMessageBox accessDialog( master.mainWindow() );
		accessDialog.setWindowTitle( tr( "Remote access" ) );
		accessDialog.setText( tr( "No computer is selected. Choose a computer on the local network "
								  "or enter its hostname or IP address." ) );
		auto discoverButton = accessDialog.addButton( tr( "Discover on local network" ), QMessageBox::AcceptRole );
		auto manualButton = accessDialog.addButton( tr( "Enter address" ), QMessageBox::ActionRole );
		accessDialog.addButton( QMessageBox::Cancel );
		accessDialog.exec();

		QString hostAddress;
		if( accessDialog.clickedButton() == discoverButton )
		{
			const auto discoveredComputers = discoverLocalDigiAgentComputers( master.mainWindow() );
			if( discoveredComputers.isEmpty() )
			{
				QMessageBox::information( master.mainWindow(), tr( "DigiAgent discovery" ),
									  tr( "No DigiAgent computers were found. Make sure the DigiAgent service "
									  "is running and reachable on the local network." ) );
				return false;
			}

			if( discoveredComputers.size() == 1 )
			{
				hostAddress = discoveredComputers.constFirst();
			}
			else
			{
				bool accepted = false;
				hostAddress = QInputDialog::getItem( master.mainWindow(), tr( "Choose a computer" ),
													tr( "Choose a discovered computer to connect to using the configured authentication key:" ),
													discoveredComputers, 0, false, &accepted );
				if( accepted == false )
				{
					return false;
				}
			}
		}
		else if( accessDialog.clickedButton() == manualButton )
		{
			hostAddress = QInputDialog::getText( master.mainWindow(), tr( "Remote access" ),
													 tr( "Enter the computer hostname or IP address:" ) );
		}
		else
		{
			return false;
		}

		if (hostAddress.isEmpty())
		{
			return false;
		}

		Computer customComputer;
		customComputer.setHostAddress(hostAddress);
		customComputer.setDisplayName(hostAddress);

		createRemoteAccessWindow(ComputerControlInterface::Pointer::create(customComputer), viewOnly);
	}

	return false;
}



bool RemoteAccessFeaturePlugin::handleFeatureMessage(ComputerControlInterface::Pointer computerControlInterface,
													 const FeatureMessage& message)
{
	Q_UNUSED(computerControlInterface)

	if (message.featureUid() == m_clipboardExchangeFeature.uid() && m_clipboardSynchronizationDisabled == false)
	{
		for (auto it = m_vncViews.constBegin(), end = m_vncViews.constEnd(); it != end; ++it)
		{
			if (it->first && it->second->computerControlInterface() == computerControlInterface)
			{
				loadClipboardData(message);
			}
		}

		return true;
	}

	return false;
}



bool RemoteAccessFeaturePlugin::handleFeatureMessage(VeyonServerInterface &server,
													 const MessageContext &messageContext,
													 const FeatureMessage &message)
{
	Q_UNUSED(messageContext)

	if (message.featureUid() == m_remoteViewFeature.uid() ||
		message.featureUid() == m_remoteControlFeature.uid())
	{
		if (message.command<FeatureCommand>() == FeatureCommand::SetClientInputBlocked)
		{
			const bool blocked = message.argument(Argument::Blocked).toBool();
			VeyonCore::platform().inputDeviceFunctions().blockClientInput( blocked );
			server.featureWorkerManager().sendMessageToManagedSystemWorker(message);
			server.featureWorkerManager().sendMessageToUnmanagedSessionWorker(message);
			return true;
		}
		if (message.command<FeatureCommand>() == FeatureCommand::SetPrivacyScreen)
		{
			const bool enabled = message.argument(Argument::Enabled).toBool();
			setPrivacyScreen(enabled);
			server.featureWorkerManager().sendMessageToManagedSystemWorker(message);
			server.featureWorkerManager().sendMessageToUnmanagedSessionWorker(message);
			return true;
		}

		// forward message to worker
		server.featureWorkerManager().sendMessageToUnmanagedSessionWorker(message);
		return true;
	}
	else if (message.featureUid() == m_clipboardExchangeFeature.uid() && m_clipboardSynchronizationDisabled == false)
	{
		loadClipboardData(message);
		return true;
	}

	return false;
}



bool RemoteAccessFeaturePlugin::handleFeatureMessage(VeyonWorkerInterface &worker, const FeatureMessage &message)
{
	Q_UNUSED(worker)

	if (message.featureUid() == m_remoteControlFeature.uid())
	{
		if (message.command<FeatureCommand>() == FeatureCommand::SetClientInputBlocked)
		{
			const bool blocked = message.argument(Argument::Blocked).toBool();
			VeyonCore::platform().inputDeviceFunctions().blockClientInput( blocked );
			return true;
		}

		if (message.command<FeatureCommand>() == FeatureCommand::SetPrivacyScreen)
		{
			const bool enabled = message.argument(Argument::Enabled).toBool();
			setPrivacyScreen(enabled);
			return true;
		}
	}

	if (message.featureUid() == m_remoteViewFeature.uid() ||
		message.featureUid() == m_remoteControlFeature.uid())
	{
		const auto viewOnly = message.featureUid() == m_remoteViewFeature.uid() ||
							  remoteControlEnabled() == false;

		remoteAccess(message.argument(Argument::HostName).toString(), viewOnly);

		return true;
	}

	return false;
}



void RemoteAccessFeaturePlugin::setPrivacyScreen(bool enabled)
{
#ifdef Q_OS_WIN
	if (enabled)
	{
		// Golden Rule: Lock student physical input and blank out monitor for complete privacy
		VeyonCore::platform().inputDeviceFunctions().blockClientInput( true );
		SendMessage(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, (LPARAM)2);

		if (!m_privacyTimer)
		{
			m_privacyTimer = new QTimer(this);
			connect(m_privacyTimer, &QTimer::timeout, this, [this]() {
				SendMessage(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, (LPARAM)2);
			});
		}
		m_privacyTimer->start(1000);
	}
	else
	{
		if (m_privacyTimer)
		{
			m_privacyTimer->stop();
		}

		VeyonCore::platform().inputDeviceFunctions().blockClientInput( false );
		// Turn physical monitors back on
		SendMessage(HWND_BROADCAST, WM_SYSCOMMAND, SC_MONITORPOWER, (LPARAM)-1);
		mouse_event(MOUSEEVENTF_MOVE, 0, 1, 0, 0);
		mouse_event(MOUSEEVENTF_MOVE, 0, (DWORD)-1, 0, 0);
	}
#else
	Q_UNUSED(enabled);
#endif
}



void RemoteAccessFeaturePlugin::sendAsyncFeatureMessages(VeyonServerInterface& server,
														 const MessageContext& messageContext)
{
	if( messageContext.ioDevice() == nullptr )
	{
		return;
	}

	const auto clipboardDataVersion = messageContext.ioDevice()->property(clipboardDataVersionProperty()).toInt();

	if (m_clipboardSynchronizationDisabled == false && clipboardDataVersion != m_clipboardDataVersion)
	{
		FeatureMessage message{m_clipboardExchangeFeature.uid()};

		m_clipboardDataMutex.lock();
		storeClipboardData(&message, m_clipboardText, m_clipboardImage);
		m_clipboardDataMutex.unlock();

		server.sendFeatureMessageReply(messageContext, message);
		messageContext.ioDevice()->setProperty(clipboardDataVersionProperty(), m_clipboardDataVersion);
	}
}



QStringList RemoteAccessFeaturePlugin::commands() const
{
	return m_commands.keys();
}



QString RemoteAccessFeaturePlugin::commandHelp( const QString& command ) const
{
	return m_commands.value( command );
}



CommandLinePluginInterface::RunResult RemoteAccessFeaturePlugin::handle_view( const QStringList& arguments )
{
	if( arguments.count() < 1 )
	{
		return NotEnoughArguments;
	}

	if( remoteViewEnabled() == false )
	{
		return InvalidCommand;
	}

	if (remoteAccess(arguments.first(), true))
	{
		qApp->exec();
		return Successful;
	}

	return Failed;
}



CommandLinePluginInterface::RunResult RemoteAccessFeaturePlugin::handle_control( const QStringList& arguments )
{
	if( arguments.count() < 1 )
	{
		return NotEnoughArguments;
	}

	if( remoteControlEnabled() == false )
	{
		return InvalidCommand;
	}

	if (remoteAccess(arguments.first(), false))
	{
		qApp->exec();
		return Successful;
	}

	return Failed;
}



CommandLinePluginInterface::RunResult RemoteAccessFeaturePlugin::handle_help( const QStringList& arguments )
{
	if( arguments.value( 0 ) == QLatin1String("view") )
	{
		printf( "\nremoteaccess view <host>\n\n" );
		return NoResult;
	}
	else if( arguments.value( 0 ) == QLatin1String("control") )
	{
		printf( "\nremoteaccess control <host>\n}n" );
		return NoResult;
	}

	return InvalidCommand;
}



bool RemoteAccessFeaturePlugin::remoteViewEnabled() const
{
	return VeyonCore::config().disabledFeatures().contains( m_remoteViewFeature.uid().toString() ) == false;

}



bool RemoteAccessFeaturePlugin::remoteControlEnabled() const
{
	return VeyonCore::config().disabledFeatures().contains( m_remoteControlFeature.uid().toString() ) == false;
}



bool RemoteAccessFeaturePlugin::initAuthentication()
{
	if( VeyonCore::instance()->initAuthentication() == false )
	{
		vWarning() << "Could not initialize authentication";
		return false;
	}

	return true;
}



bool RemoteAccessFeaturePlugin::remoteAccess( const QString& hostAddress, bool viewOnly )
{
	if( initAuthentication() == false )
	{
		return false;
	}

	Computer remoteComputer;
	remoteComputer.setDisplayName(hostAddress);
	remoteComputer.setHostAddress(hostAddress);

	if( remoteControlEnabled() == false )
	{
		viewOnly = true;
	}

	createRemoteAccessWindow(ComputerControlInterface::Pointer::create(remoteComputer), viewOnly);

	return true;
}



void RemoteAccessFeaturePlugin::createRemoteAccessWindow(const ComputerControlInterface::Pointer& computerControlInterface,
														 bool viewOnly)
{
	auto widget = new RemoteAccessWidget(computerControlInterface, viewOnly,
										  remoteViewEnabled() && remoteControlEnabled());

	// forward clipboard changes as long as the widget exists
	connect(QGuiApplication::clipboard(), &QClipboard::dataChanged, widget, [=, this]()
			 {
				 sendClipboardData(widget->computerControlInterface());
			 });

	connect(widget, &QObject::destroyed, this, [this](QObject* view) {
		for (auto it = m_vncViews.begin(); it != m_vncViews.end();) // clazy:exclude=detaching-member
		{
			if (it->first == nullptr || it->first == view)
			{
				it = m_vncViews.erase(it);
			}
			else
			{
				it++;
			}
		}
	});

	m_vncViews.append(qMakePair(widget, widget->vncView()));
}



void RemoteAccessFeaturePlugin::storeClipboardData(FeatureMessage *message, const QString& text, const QImage& image)
{
	QBuffer buffer;
	buffer.open(QIODevice::WriteOnly);
	image.save(&buffer, clipboardImageFormat());
	buffer.close();

	message->addArgument(Argument::ClipboardText, text);
	message->addArgument(Argument::ClipboardImage, buffer.data());
}



void RemoteAccessFeaturePlugin::loadClipboardData(const FeatureMessage &message)
{
	if (m_clipboardSynchronizationDisabled)
	{
		return;
	}

	const auto clipboard = QGuiApplication::clipboard();

	const auto text = message.argument(Argument::ClipboardText).toString();
	if (text.isEmpty() == false && clipboard->text() != text)
	{
		clipboard->setText(text);
	}

	// TODO: better support for image I/O on Windows via QWindowsMime

	const auto image = QImage::fromData(message.argument(Argument::ClipboardImage).toByteArray(),
										 clipboardImageFormat());
	if (image.isNull() == false && clipboard->image() != image)
	{
		clipboard->setImage(image);
	}
}



void RemoteAccessFeaturePlugin::sendClipboardData(ComputerControlInterface::Pointer computerControlInterface)
{
	if (m_clipboardSynchronizationDisabled)
	{
		return;
	}

	FeatureMessage message{m_clipboardExchangeFeature.uid()};

	const auto clipboard = QGuiApplication::clipboard();

	// TODO: better support for image I/O on Windows via QWindowsMime
	storeClipboardData(&message, clipboard->text(), clipboard->image());

	computerControlInterface->sendFeatureMessage(message);
}



void RemoteAccessFeaturePlugin::updateClipboardData()
{
	if (m_clipboardSynchronizationDisabled)
	{
		return;
	}

	m_clipboardDataMutex.lock();

	const auto clipboard = QGuiApplication::clipboard();

	if (m_clipboardText != clipboard->text())
	{
		m_clipboardText = clipboard->text();
		++m_clipboardDataVersion;
	}

	// TODO: better support for image I/O on Windows via QWindowsMime
	if (m_clipboardImage != clipboard->image())
	{
		m_clipboardImage = clipboard->image();
		++m_clipboardDataVersion;
	}

	m_clipboardDataMutex.unlock();
}
